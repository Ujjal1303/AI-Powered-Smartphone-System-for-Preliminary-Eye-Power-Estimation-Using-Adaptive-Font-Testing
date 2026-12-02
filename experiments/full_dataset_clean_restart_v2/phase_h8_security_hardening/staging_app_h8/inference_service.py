import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'models' / 'source'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from config import FEATURE_COLS
MYOPIA_CUTOFF = -0.50
import phase3_full_run1 as p3
from model_loader import load_ensembles, ensemble_config_summary


class InferenceService:
    def __init__(self):
        self.ensembles = load_ensembles()
        self.config_summary = ensemble_config_summary(self.ensembles)

    def health(self):
        return {
            'status':'ok',
            'cutoff_D': MYOPIA_CUTOFF,
            'models': {k: {'n_folds': len(v), 'task': v[0].task, 'model': v[0].model} for k,v in self.ensembles.items()},
            'config_summary': self.config_summary,
        }

    def _predict_loaded(self, lm, df):
        obj = lm.obj
        if 'model' in obj:
            mdl = obj['model']
            if lm.model == 'UV1':
                X = df[['participant_id','eye'] + FEATURE_COLS].copy()
            else:
                extra = tuple(getattr(mdl,'extra_cols',()))
                extra_ff = bool(getattr(mdl,'extra_ff',False))
                X, _ = p3.prepare_uv_df(df, extra_cols=extra, extra_ff=extra_ff)
                # Respect each fold's own required feature columns. Missing raw columns
                # are left absent only if truly not provided; no fabrication.
            full = mdl.predict_full(X)
            if lm.task == 'reg':
                pred = full['sphere_pred'].values.astype(float)
                lo = full['lo'].values.astype(float) if 'lo' in full.columns else None
                hi = full['hi'].values.astype(float) if 'hi' in full.columns else None
                return pred, {'lo':lo.tolist() if lo is not None else None, 'hi':hi.tolist() if hi is not None else None}
            else:
                pred = full['p_myopia'].values.astype(float)
                thr = float(getattr(mdl,'threshold_',0.5))
                return pred, {'threshold':thr}
        w = obj['wrapper']
        Xraw = df[FEATURE_COLS].values.astype(float)
        tfm = w.get('transform') or w.get('preprocessor')
        if hasattr(tfm,'transform_scaled'): X = tfm.transform_scaled(Xraw)
        elif isinstance(tfm,dict) and 'preprocessor' in tfm: X = tfm['preprocessor'].transform_scaled(Xraw)
        elif isinstance(tfm,dict) and 'transform' in tfm:
            t=tfm['transform']; X=t(Xraw)[1] if callable(t) else t.transform_scaled(Xraw)
        else:
            X=tfm(Xraw)[1]
        est=w['estimator']
        if lm.task=='cls' and hasattr(est,'predict_proba'):
            pred=est.predict_proba(X)[:,1].astype(float)
        else:
            pred=est.predict(X).reshape(-1).astype(float)
        return pred, {'threshold':0.5 if lm.task=='cls' else None}

    def _ensemble_predict(self, key, df):
        folds=self.ensembles[key]
        preds=[]; details=[]
        for lm in folds:
            p, d = self._predict_loaded(lm, df)
            preds.append(np.asarray(p,dtype=float))
            details.append({'fold':lm.fold,'pred':[float(x) for x in p], **d, 'config': lm.config_meta})
        P=np.stack(preds, axis=0)
        mean=P.mean(axis=0)
        std=P.std(axis=0)
        return mean, std, details

    def predict(self, feat_df):
        # feat_df must contain participant_id, eye, FEATURE_COLS
        df=feat_df.copy()
        df['participant_id']=df['participant_id'].astype(str)
        df['eye']=df['eye'].astype(str).str.lower()
        # validate required cols
        for c in ['participant_id','eye'] + FEATURE_COLS:
            if c not in df.columns:
                raise ValueError(f'Missing required feature column: {c}')
        df=df.sort_values('eye').reset_index(drop=True)
        warnings=[]
        if df['participant_id'].nunique()!=1:
            raise ValueError('Only one participant_id per prediction request is supported.')
        eyes=set(df['eye'])
        if not eyes.issubset({'left','right'}):
            raise ValueError('eye must be left/right (or OS/OD mapped before call).')
        if len(eyes)==1:
            warnings.append('Single-eye input: UV2 fellow-eye features will use missing-fellow handling (train median) inside model; confidence may be reduced.')
        # Ensure raw columns present for RAW_V2 folds: keep NaN if unavailable, never fabricate.
        raw_prefixes=('near_rt_','near_correct_','near_blur_','far_rt_','far_correct_','far_blur_')
        raw_cols=[c for c in df.columns if c.startswith(raw_prefixes)]
        for c in raw_cols:
            df[c]=pd.to_numeric(df[c], errors='coerce')

        reg_mean, reg_std, reg_details = self._ensemble_predict('reg_uv2', df)
        cls_rf_mean, cls_rf_std, cls_rf_details = self._ensemble_predict('cls_rf', df)
        cls_uv2_mean, cls_uv2_std, cls_uv2_details = self._ensemble_predict('cls_uv2', df)

        results=[]
        for i,row in df.iterrows():
            sphere=float(reg_mean[i]); sphere_std=float(reg_std[i])
            p_rf=float(cls_rf_mean[i]); p_rf_std=float(cls_rf_std[i])
            p_uv2=float(cls_uv2_mean[i]); p_uv2_std=float(cls_uv2_std[i])
            label_rf = 'Myopia' if sphere <= MYOPIA_CUTOFF else 'Normal'  # clinical label by sphere cutoff? keep both
            # Classification probability is from RF; clinical cutoff is -0.50D on sphere.
            cls_label_by_cutoff = 'Myopia' if sphere <= MYOPIA_CUTOFF else 'Normal'
            cls_label_by_rf_prob = 'Myopia' if p_rf >= 0.5 else 'Normal'
            results.append({
                'eye': row['eye'],
                'eye_label': 'OD (Right)' if row['eye']=='right' else 'OS (Left)',
                'sphere_d_mean': sphere,
                'sphere_d_std': sphere_std,
                'classification': {
                    'primary_model':'RandomForest_5fold_ensemble',
                    'p_myopia_mean':p_rf,
                    'p_myopia_std':p_rf_std,
                    'label_by_probability':cls_label_by_rf_prob,
                    'label_by_sphere_cutoff':cls_label_by_cutoff,
                    'cutoff_d':MYOPIA_CUTOFF,
                },
                'secondary_classification': {
                    'model':'UV2_5fold_ensemble_heterogeneous_configs',
                    'p_myopia_mean':p_uv2,
                    'p_myopia_std':p_uv2_std,
                    'label_by_probability':'Myopia' if p_uv2>=0.5 else 'Normal',
                    'config_heterogeneity_disclosed':True,
                },
                'regression': {
                    'primary_model':'UV2_5fold_ensemble_heterogeneous_configs',
                    'sphere_d_mean':sphere,
                    'sphere_d_std':sphere_std,
                    'config_heterogeneity_disclosed':True,
                }
            })
        return {
            'participant_id': str(df['participant_id'].iloc[0]),
            'cutoff_d': MYOPIA_CUTOFF,
            'n_eyes': len(results),
            'warnings': warnings,
            'disclaimer':'Research screening estimate only. Not a clinical diagnosis. Requires professional eye examination.',
            'results': results,
            'details': {
                'reg_uv2': reg_details,
                'cls_rf': cls_rf_details,
                'cls_uv2': cls_uv2_details,
            },
            'config_summary': self.config_summary,
        }
