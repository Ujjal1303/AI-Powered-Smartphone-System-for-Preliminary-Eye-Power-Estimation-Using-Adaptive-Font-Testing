from __future__ import annotations
from pathlib import Path
from typing import Optional, List
import numpy as np
import pandas as pd
import joblib
from .base import ModelAdapter, AdapterError, ValidationResult, FeatureBundle, RegressionOutput, ClassificationOutput, FROZEN_CUTOFF_D, sha256_file, ensure_columns_exact

UV1_REQUIRED = ['near_min_font','near_accuracy','near_response_time','latency_slope','far_min_font','far_accuracy','far_response_time','far_latency_slope','age','cs_factor','A_max','uv_acc_gap','uv_font_gap','uv_rt_gap','uv_slope_gap']

class PhaseDUV1Adapter(ModelAdapter):
    adapter_id = 'phaseD_uv1'
    model_family = 'uv1'

    def __init__(self):
        self.model = None
        self.manifest_entry = None
        self.task = None
        self.expected_features = UV1_REQUIRED.copy()

    def load_model(self, config: dict) -> None:
        path = Path(config['artifact_path'])
        if not path.exists():
            raise AdapterError('ARTIFACT_MISSING', f'Artifact missing: {path}')
        actual = sha256_file(path)
        expected = config.get('sha256')
        if expected and actual != expected:
            raise AdapterError('ARTIFACT_HASH_MISMATCH', 'SHA256 mismatch', {'expected': expected, 'actual': actual})
        obj = joblib.load(path)
        if type(obj).__name__ != 'UVModel':
            raise AdapterError('UNSUPPORTED_MODEL_CLASS', f'Expected UVModel, got {type(obj).__name__}')
        full = list(obj.views_['full'])
        if full != UV1_REQUIRED:
            raise AdapterError('SCHEMA_ORDER_MISMATCH', 'UV1 full view schema mismatch', {'artifact': full})
        if config.get('feature_names') and list(config['feature_names']) != full:
            raise AdapterError('SCHEMA_ORDER_MISMATCH', 'Manifest feature names mismatch', {'manifest': config.get('feature_names'), 'artifact': full})
        task = config.get('task')
        if task not in ('regression','classification'):
            raise AdapterError('MAPPING_NOT_VERIFIED', f'Unverified task: {task}')
        self.model = obj
        self.task = task
        self.manifest_entry = config

    def validate_input(self, request: dict) -> ValidationResult:
        errs=[]; warns=[]
        feats = request.get('features') if isinstance(request, dict) else None
        if not isinstance(feats, dict):
            return ValidationResult(False, [AdapterError('SCHEMA_MISSING_COLUMN','features dict required')])
        missing=[c for c in self.expected_features if c not in feats]
        extra=[c for c in feats.keys() if c not in self.expected_features]
        if missing: errs.append(AdapterError('SCHEMA_MISSING_COLUMN', f'Missing: {missing}', {'missing':missing}))
        if extra: errs.append(AdapterError('SCHEMA_EXTRA_COLUMN', f'Extra: {extra}', {'extra':extra}))
        if errs: return ValidationResult(False, errs, warns)
        for k in self.expected_features:
            v=feats[k]
            try: fv=float(v)
            except Exception:
                errs.append(AdapterError('SCHEMA_DTYPE_INVALID', f'Non-numeric {k}')); break
            if not np.isfinite(fv):
                errs.append(AdapterError('SCHEMA_DTYPE_INVALID', f'Non-finite {k}')); break
        return ValidationResult(len(errs)==0, errs, warns, normalized={'features':feats})

    def transform_features(self, validated_input: dict) -> FeatureBundle:
        feats=validated_input['features']
        X=pd.DataFrame([{k: float(feats[k]) for k in self.expected_features}])
        X=ensure_columns_exact(X, self.expected_features)
        return FeatureBundle(X=X, feature_names=self.expected_features.copy(), schema_id='phaseD_uv1_v1')

    def _predict_full(self, X):
        if not hasattr(self.model, 'predict_full'):
            raise AdapterError('UNSUPPORTED_MODEL_CLASS','UV1 missing predict_full')
        return self.model.predict_full(X)

    def predict_regression(self, features: FeatureBundle) -> Optional[RegressionOutput]:
        if self.task != 'regression': return None
        full=self._predict_full(features.X)
        if 'sphere_pred' not in full.columns:
            raise AdapterError('OUTPUT_CONTRACT_VIOLATION','UV1 predict_full missing sphere_pred')
        pred=float(full['sphere_pred'].iloc[0])
        if not np.isfinite(pred):
            raise AdapterError('PREDICTION_NONFINITE','Non-finite sphere_pred')
        ci_low=ci_high=None
        warnings=['CI/std not emitted: single-artifact deployment CI not validated in H2; no fabrication']
        # Do not emit CI even if columns exist, per H2 restriction/uncertainty rule.
        return RegressionOutput(sphere_d_mean=pred, sphere_d_std=None, ci_low=ci_low, ci_high=ci_high, supported=True, warnings=warnings)

    def predict_classification(self, features: FeatureBundle) -> Optional[ClassificationOutput]:
        if self.task != 'classification': return None
        full=self._predict_full(features.X)
        if 'p_myopia' not in full.columns:
            raise AdapterError('OUTPUT_CONTRACT_VIOLATION','UV1 predict_full missing p_myopia')
        p=float(full['p_myopia'].iloc[0])
        if not np.isfinite(p) or p<0 or p>1:
            raise AdapterError('PREDICTION_NONFINITE','Invalid p_myopia')
        thr=float(getattr(self.model,'threshold_',0.5))
        label='Myopia' if p>=thr else 'Normal'
        return ClassificationOutput(p_myopia=p, p_myopia_std=None, threshold=thr, label_by_probability=label,
                                    label_by_sphere_cutoff=None, cutoff_d=FROZEN_CUTOFF_D, supported=True,
                                    warnings=['p_myopia_std not available for single artifact; no fabrication'])
