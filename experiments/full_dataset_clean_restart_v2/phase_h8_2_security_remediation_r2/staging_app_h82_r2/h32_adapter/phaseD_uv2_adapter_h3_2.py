from __future__ import annotations
from pathlib import Path
from typing import Optional, List
import numpy as np
import pandas as pd
import joblib
from .base import (
    AdapterError, ValidationResult, FeatureBundle, RegressionOutput, ClassificationOutput,
    FROZEN_CUTOFF_D, sha256_file, ensure_columns_exact
)

UV2_REQUIRED_31: List[str] = [
    'near_min_font','near_accuracy','near_response_time','latency_slope',
    'far_min_font','far_accuracy','far_response_time','far_latency_slope',
    'age','cs_factor','A_max',
    'uv_acc_gap','uv_font_gap','uv_rt_gap','uv_slope_gap',
    'ff_near_min_font','ff_near_accuracy','ff_near_response_time','ff_latency_slope',
    'ff_far_min_font','ff_far_accuracy','ff_far_response_time','ff_far_latency_slope',
    'own_minus_ff_near_min_font','own_minus_ff_near_accuracy','own_minus_ff_near_response_time','own_minus_ff_latency_slope',
    'own_minus_ff_far_min_font','own_minus_ff_far_accuracy','own_minus_ff_far_response_time','own_minus_ff_far_latency_slope'
]
FF_OWN_MINUS = [c for c in UV2_REQUIRED_31 if c.startswith('ff_') or c.startswith('own_minus_ff_')]

class PhaseDUV2AdapterH32:
    """Independent H3.2 staging adapter for Phase D UV2 (HybridUV2) artifacts.
    Behavioral reference: H3.1 repaired adapter; implementation independent.
    """
    adapter_id = 'phaseD_uv2_h3_2'
    model_family = 'uv2_hybrid'
    cutoff_d = FROZEN_CUTOFF_D

    def __init__(self):
        self.model = None
        self.manifest_entry = None
        self.task = None
        self.expected_features = UV2_REQUIRED_31.copy()

    def load_model(self, config: dict) -> None:
        path = Path(config['artifact_path'])
        if not path.exists():
            raise AdapterError('ARTIFACT_MISSING', f'Artifact missing: {path}')
        actual = sha256_file(path)
        expected_hash = config.get('sha256')
        if expected_hash and actual != expected_hash:
            raise AdapterError('ARTIFACT_HASH_MISMATCH', 'SHA256 mismatch', {'expected': expected_hash, 'actual': actual})
        obj = joblib.load(path)
        if type(obj).__name__ != 'HybridUV2':
            raise AdapterError('UNSUPPORTED_MODEL_CLASS', f'Expected HybridUV2, got {type(obj).__name__}')
        cols = list(getattr(obj, 'feature_cols_', []))
        if cols != UV2_REQUIRED_31:
            raise AdapterError('SCHEMA_ORDER_MISMATCH', 'UV2 feature_cols_ mismatch actual artifact schema', {'artifact': cols})
        manifest_cols = config.get('feature_names')
        if manifest_cols and list(manifest_cols) != cols:
            raise AdapterError('SCHEMA_ORDER_MISMATCH', 'Manifest feature_names mismatch artifact', {'manifest': manifest_cols, 'artifact': cols})
        if bool(getattr(obj, 'extra_ff', False)) or list(getattr(obj, 'extra_cols', [])):
            raise AdapterError('MAPPING_NOT_VERIFIED', 'Unsupported extra_ff/extra_cols for H3.2', {'extra_ff': getattr(obj,'extra_ff',None), 'extra_cols': list(getattr(obj,'extra_cols',[]))})
        task = config.get('task')
        if task not in ('regression', 'classification'):
            raise AdapterError('MAPPING_NOT_VERIFIED', f'Unverified task: {task}')
        self.model = obj
        self.task = task
        self.manifest_entry = config

    def _normalize_eye(self, eye):
        e = str(eye).strip().lower()
        if e in ('od','right'): return 'right'
        if e in ('os','left'): return 'left'
        raise AdapterError('SCHEMA_DTYPE_INVALID', f'Invalid eye designation: {eye}')

    def validate_input(self, request: dict) -> ValidationResult:
        errs=[]; warns=[]
        if not isinstance(request, dict):
            return ValidationResult(False, [AdapterError('SCHEMA_DTYPE_INVALID','request must be dict')])
        feats = request.get('features')
        if not isinstance(feats, dict):
            return ValidationResult(False, [AdapterError('SCHEMA_MISSING_COLUMN','features dict required')])
        missing=[c for c in self.expected_features if c not in feats]
        extra=[c for c in feats.keys() if c not in self.expected_features]
        if missing: errs.append(AdapterError('SCHEMA_MISSING_COLUMN', f'Missing required features: {missing}', {'missing':missing}))
        if extra: errs.append(AdapterError('SCHEMA_EXTRA_COLUMN', f'Unexpected additional features: {extra}', {'extra':extra}))
        pid=request.get('participant_id')
        eye=request.get('eye')
        if pid is None or str(pid).strip()=='':
            errs.append(AdapterError('SCHEMA_MISSING_COLUMN','participant_id required for UV2 runtime contract'))
        try:
            eye_n=self._normalize_eye(eye) if eye is not None and str(eye).strip()!='' else None
        except AdapterError as e:
            errs.append(e); eye_n=None
        if eye_n is None and not any(e.code=='SCHEMA_DTYPE_INVALID' and 'eye' in e.message for e in errs):
            errs.append(AdapterError('SCHEMA_MISSING_COLUMN','eye (OD/OS/right/left) required for UV2 runtime contract'))
        if errs: return ValidationResult(False, errs, warns)
        # Validate feature values. No fabrication.
        for k in self.expected_features:
            v = feats[k]
            try:
                fv = float(v)
            except Exception:
                errs.append(AdapterError('SCHEMA_DTYPE_INVALID', f'Non-numeric feature {k}'))
                break
            if not np.isfinite(fv):
                if k in FF_OWN_MINUS:
                    errs.append(AdapterError('MAPPING_NOT_VERIFIED', f'Missing/non-finite fellow-eye feature {k}; fabrication not allowed'))
                else:
                    errs.append(AdapterError('SCHEMA_DTYPE_INVALID', f'Non-finite required feature {k}'))
                break
        if errs: return ValidationResult(False, errs, warns)
        return ValidationResult(True, [], warns, normalized={'features':feats,'participant_id':str(pid),'eye':eye_n})

    def transform_features(self, validated_input: dict) -> FeatureBundle:
        feats=validated_input['features']
        row={k: float(feats[k]) for k in self.expected_features}
        feat_only = ensure_columns_exact(pd.DataFrame([row])[self.expected_features].copy(), self.expected_features)
        # UV2 runtime contract: build_v2_features groups by participant_id, eye.
        feat_only['participant_id']=validated_input['participant_id']
        feat_only['eye']=validated_input['eye']
        return FeatureBundle(X=feat_only, feature_names=self.expected_features.copy(), schema_id='phaseD_uv2_h3_2_v1', meta={'participant_id':validated_input['participant_id'],'eye':validated_input['eye']})

    def predict_regression(self, features: FeatureBundle) -> Optional[RegressionOutput]:
        if self.task != 'regression': return None
        if not hasattr(self.model,'predict_full'):
            raise AdapterError('UNSUPPORTED_MODEL_CLASS','UV2 missing predict_full')
        full = self.model.predict_full(features.X)
        if 'sphere_pred' not in full.columns:
            raise AdapterError('OUTPUT_CONTRACT_VIOLATION','predict_full missing sphere_pred')
        pred = float(full['sphere_pred'].iloc[0])
        if not np.isfinite(pred):
            raise AdapterError('PREDICTION_NONFINITE','Non-finite sphere_pred')
        return RegressionOutput(sphere_d_mean=pred, sphere_d_std=None, ci_low=None, ci_high=None, supported=True,
                                warnings=['CI/std not emitted in H3.2; no fabrication'])

    def predict_classification(self, features: FeatureBundle) -> Optional[ClassificationOutput]:
        if self.task != 'classification': return None
        if not hasattr(self.model,'predict_full'):
            raise AdapterError('UNSUPPORTED_MODEL_CLASS','UV2 missing predict_full')
        full = self.model.predict_full(features.X)
        if 'p_myopia' not in full.columns:
            raise AdapterError('OUTPUT_CONTRACT_VIOLATION','predict_full missing p_myopia')
        p = float(full['p_myopia'].iloc[0])
        if not np.isfinite(p) or p<0 or p>1:
            raise AdapterError('PREDICTION_NONFINITE','Invalid p_myopia')
        thr = float(getattr(self.model,'threshold_',0.5))
        label = 'Myopia' if p>=thr else 'Normal'
        return ClassificationOutput(p_myopia=p, p_myopia_std=None, threshold=thr, label_by_probability=label,
                                    label_by_sphere_cutoff=None, cutoff_d=FROZEN_CUTOFF_D, supported=True,
                                    warnings=['p_myopia_std not available for single artifact; no fabrication'])

    def format_response(self, reg: Optional[RegressionOutput], cls: Optional[ClassificationOutput], context: dict) -> dict:
        sphere = reg.sphere_d_mean if reg else None
        label_cutoff = ('Myopia' if sphere <= self.cutoff_d else 'Normal') if sphere is not None else None
        resp = {
            'ok': True,
            'adapter_id': self.adapter_id,
            'model_backend': context.get('model_backend','phaseD_uv2_h3_2'),
            'model_version': context.get('model_id'),
            'staging': True,
            'cutoff_d': self.cutoff_d,
            'regression_unit': 'D',
            'n_eyes': context.get('n_eyes',1),
            'warnings': list(context.get('warnings',[])),
            'disclaimer': 'Research screening estimate only. Not a clinical diagnosis. Staging evaluation - not promoted.',
            'results': []
        }
        eye=context.get('eye','unknown')
        r={'eye':eye,'eye_label':'OD (Right)' if eye=='right' else 'OS (Left)' if eye=='left' else str(eye)}
        if reg:
            r['sphere_d_mean']=float(reg.sphere_d_mean); r['sphere_d_std']=reg.sphere_d_std; r['confidence_interval_d']=None
            r['regression']={'primary_model':context.get('model_id'),'sphere_d_mean':r['sphere_d_mean'],'sphere_d_std':None}
        if cls:
            cls.label_by_sphere_cutoff=label_cutoff
            r['classification']={'primary_model':context.get('model_id'),'p_myopia_mean':float(cls.p_myopia),'p_myopia_std':None,'label_by_probability':cls.label_by_probability,'label_by_sphere_cutoff':cls.label_by_sphere_cutoff,'cutoff_d':self.cutoff_d,'threshold':cls.threshold}
        resp['results'].append(r)
        resp['ci_supported']=False
        resp['uncertainty_supported']=False
        return resp
