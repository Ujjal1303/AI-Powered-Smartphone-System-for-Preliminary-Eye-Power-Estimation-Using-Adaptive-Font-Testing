from __future__ import annotations
import json, sys, importlib.util, warnings
from pathlib import Path
from typing import Dict, Any, Optional
import numpy as np
import pandas as pd

warnings.filterwarnings('ignore')
ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]  # .../vision-screen-main
STAGING_CFG = json.loads((ROOT/'staging_model_configuration.json').read_text(encoding='utf-8'))

# ensure src modules for UV2 unpickling
for n in ['uv_model','uv_model_v2','config']:
    modp = REPO/'src'/f'{n}.py'
    if n not in sys.modules and modp.exists():
        spec=importlib.util.spec_from_file_location(n, modp)
        m=importlib.util.module_from_spec(spec); sys.modules[n]=m; spec.loader.exec_module(m)

# load H3.2 adapter from staged copy
h32_dir = ROOT/'h32_adapter'
if str(h32_dir.parent) not in sys.path:
    sys.path.insert(0, str(h32_dir.parent))
spec=importlib.util.spec_from_file_location('h32_adapter.base', h32_dir/'base.py')
base_mod=importlib.util.module_from_spec(spec); sys.modules['h32_adapter.base']=base_mod; spec.loader.exec_module(base_mod)
spec=importlib.util.spec_from_file_location('h32_adapter.phaseD_uv2_adapter_h3_2', h32_dir/'phaseD_uv2_adapter_h3_2.py')
uv2_mod=importlib.util.module_from_spec(spec); sys.modules['h32_adapter.phaseD_uv2_adapter_h3_2']=uv2_mod; spec.loader.exec_module(uv2_mod)
PhaseDUV2AdapterH32 = uv2_mod.PhaseDUV2AdapterH32
UV2_REQUIRED_31 = uv2_mod.UV2_REQUIRED_31

# Phase 3 fallback service
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from inference_service import InferenceService as Phase3InferenceService

MANIFEST = json.loads((REPO/'experiments/full_dataset_clean_restart_v2/phase_h2_staging/model_manifest.json').read_text(encoding='utf-8'))
MANIFEST_BY_ID = {m['model_id']: {**m, 'artifact_path': str(REPO/m['relpath'])} for m in MANIFEST['models']}

BASE8 = ['near_min_font','near_accuracy','near_response_time','latency_slope','far_min_font','far_accuracy','far_response_time','far_latency_slope']

class StagingUV2Service:
    def __init__(self):
        self.phase3 = Phase3InferenceService()
        self.reg_adapters = []
        self.cls_adapters = []
        self._loaded = False
        self.load_errors = []

    def load(self):
        if self._loaded: return
        cfg = STAGING_CFG['phaseD_uv2_h32']
        for mid in cfg['reg_model_ids']:
            a=PhaseDUV2AdapterH32(); a.load_model(MANIFEST_BY_ID[mid]); self.reg_adapters.append((mid,a))
        for mid in cfg['cls_model_ids']:
            a=PhaseDUV2AdapterH32(); a.load_model(MANIFEST_BY_ID[mid]); self.cls_adapters.append((mid,a))
        self._loaded = True

    def health(self):
        return {
            'status':'ok', 'staging':True, 'cutoff_D':-0.5,
            'default_backend':STAGING_CFG['default_backend'],
            'allowed_backends':STAGING_CFG['allowed_backends'],
            'uv2_loaded':self._loaded,
            'uv2_reg_models':[m for m,_ in self.reg_adapters],
            'uv2_cls_models':[m for m,_ in self.cls_adapters],
            'phase3': self.phase3.health()
        }

    def _validate_bilateral(self, feat_df: pd.DataFrame):
        eyes = set(feat_df['eye'].astype(str).str.lower())
        if eyes != {'left','right'}:
            return False, 'UV2 staging backend requires bilateral input (both right and left eyes) with genuine measurements; no fabrication.'
        if feat_df['participant_id'].nunique() != 1:
            return False, 'Only one participant_id per request is supported.'
        return True, ''

    def _build_uv2_features_for_eye(self, feat_df: pd.DataFrame, eye: str) -> Dict[str, float]:
        # feat_df has 11 FEATURE_COLS + participant_id + eye
        df = feat_df.copy()
        df['eye']=df['eye'].str.lower()
        own = df[df['eye']==eye].iloc[0]
        other_eye = 'left' if eye=='right' else 'right'
        fellow = df[df['eye']==other_eye].iloc[0]
        feats = {}
        # base 11
        for k in ['near_min_font','near_accuracy','near_response_time','latency_slope','far_min_font','far_accuracy','far_response_time','far_latency_slope','age','cs_factor','A_max']:
            feats[k]=float(own[k])
        # gaps
        feats['uv_acc_gap']=float(own['near_accuracy']) - float(own['far_accuracy'])
        feats['uv_font_gap']=float(own['far_min_font']) - float(own['near_min_font'])
        feats['uv_rt_gap']=float(own['far_response_time']) - float(own['near_response_time'])
        feats['uv_slope_gap']=float(own['far_latency_slope']) - float(own['latency_slope'])
        # fellow and own_minus_ff from genuine fellow-eye measurements
        for b in BASE8:
            ov=float(fellow[b]); sv=float(own[b])
            if not np.isfinite(ov) or not np.isfinite(sv):
                raise ValueError(f'Non-finite genuine measurement for {b} in {eye}/{other_eye}')
            feats[f'ff_{b}']=ov
            feats[f'own_minus_ff_{b}']=sv-ov
        # ensure exact schema
        missing=[k for k in UV2_REQUIRED_31 if k not in feats]
        if missing: raise ValueError(f'Missing mapped UV2 features: {missing}')
        return {k: float(feats[k]) for k in UV2_REQUIRED_31}

    def _predict_uv2_eye(self, feat_df: pd.DataFrame, eye: str):
        pid = str(feat_df['participant_id'].iloc[0])
        feats = self._build_uv2_features_for_eye(feat_df, eye)
        reg_preds=[]; cls_probs=[]; reg_models=[]; cls_models=[]
        for mid,a in self.reg_adapters:
            vr=a.validate_input({'features':feats,'participant_id':pid,'eye':eye})
            if not vr.ok:
                raise ValueError('; '.join(e.message for e in vr.errors))
            fb=a.transform_features(vr.normalized)
            ro=a.predict_regression(fb)
            reg_preds.append(float(ro.sphere_d_mean)); reg_models.append(mid)
        for mid,a in self.cls_adapters:
            vr=a.validate_input({'features':feats,'participant_id':pid,'eye':eye})
            if not vr.ok:
                raise ValueError('; '.join(e.message for e in vr.errors))
            fb=a.transform_features(vr.normalized)
            co=a.predict_classification(fb)
            cls_probs.append(float(co.p_myopia)); cls_models.append(mid)
        sphere = float(np.mean(reg_preds))
        p_myopia = float(np.mean(cls_probs))
        cls_label_by_prob = 'Myopia' if p_myopia >= 0.5 else 'Normal'
        cls_label_by_cutoff = 'Myopia' if sphere <= -0.5 else 'Normal'
        return {
            'eye': eye,
            'eye_label': 'OD (Right)' if eye=='right' else 'OS (Left)',
            'sphere_d_mean': sphere,
            'sphere_d_std': None,
            'confidence_interval_d': None,
            'classification': {
                'primary_model': 'PhaseD_UV2_5fold_H3.2',
                'p_myopia_mean': p_myopia,
                'p_myopia_std': None,
                'label_by_probability': cls_label_by_prob,
                'label_by_sphere_cutoff': cls_label_by_cutoff,
                'cutoff_d': -0.5,
                'threshold': 0.5,
            },
            'secondary_classification': None,
            'regression': {
                'primary_model': 'PhaseD_UV2_5fold_H3.2',
                'sphere_d_mean': sphere,
                'sphere_d_std': None,
                'config_heterogeneity_disclosed': False,
            },
            'warnings': ['CI/std not emitted for Phase D UV2 single-artifact ensemble in H4 staging; no fabrication.'],
            'model_details': {'reg_models': reg_models, 'cls_models': cls_models}
        }

    def predict(self, feat_df: pd.DataFrame, backend: str='phase3_existing') -> Dict[str, Any]:
        backend = (backend or 'phase3_existing').strip()
        if backend not in STAGING_CFG['allowed_backends']:
            raise ValueError(f'Unsupported backend: {backend}')
        if backend == 'phase3_existing':
            out = self.phase3.predict(feat_df)
            out['model_backend'] = 'phase3_existing'
            out['staging'] = True
            return out

        self.load()
        ok, msg = self._validate_bilateral(feat_df)
        if not ok:
            if STAGING_CFG.get('allow_fallback_on_uv2_rejection', True):
                out = self.phase3.predict(feat_df)
                out['model_backend'] = 'phase3_existing_fallback'
                out['staging'] = True
                out.setdefault('warnings', []).append('Phase D UV2 staging backend rejected request; fell back to Phase 3. Reason: '+msg)
                out['fallback'] = {'from':'phaseD_uv2_h32','reason':msg}
                return out
            raise ValueError(msg)

        results = [self._predict_uv2_eye(feat_df, 'right'), self._predict_uv2_eye(feat_df, 'left')]
        warnings=[]
        for r in results: warnings.extend(r.pop('warnings',[]))
        return {
            'participant_id': str(feat_df['participant_id'].iloc[0]),
            'cutoff_d': -0.5,
            'n_eyes': 2,
            'warnings': warnings,
            'disclaimer': 'Research screening estimate only. Not a clinical diagnosis. Requires professional eye examination. Staging backend - not promoted.',
            'results': results,
            'model_backend': 'phaseD_uv2_h32',
            'staging': True,
            'model_version': 'phaseD_uv2_h32_5fold',
        }
