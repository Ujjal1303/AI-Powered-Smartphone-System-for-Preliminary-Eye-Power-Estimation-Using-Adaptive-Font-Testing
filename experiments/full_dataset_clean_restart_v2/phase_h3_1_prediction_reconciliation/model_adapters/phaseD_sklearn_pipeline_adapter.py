from __future__ import annotations
from pathlib import Path
from typing import Optional, List
import numpy as np
import pandas as pd
import joblib
from .base import ModelAdapter, AdapterError, ValidationResult, FeatureBundle, RegressionOutput, ClassificationOutput, FROZEN_CUTOFF_D, sha256_file, ensure_columns_exact

FEAT36 = [
 'feat__near_accuracy','feat__near_response_time_ms','feat__near_min_font_mm',
 'feat__near_rt_8mm','feat__near_rt_5mm','feat__near_rt_3mm','feat__near_rt_2mm','feat__near_rt_1pt5mm',
 'feat__near_correct_8mm','feat__near_correct_5mm','feat__near_correct_3mm','feat__near_correct_2mm','feat__near_correct_1pt5mm',
 'feat__near_blur_8mm','feat__near_blur_5mm','feat__near_blur_3mm','feat__near_blur_2mm','feat__near_blur_1pt5mm',
 'feat__far_accuracy','feat__far_response_time_ms','feat__far_min_font_mm',
 'feat__far_rt_16mm','feat__far_rt_10mm','feat__far_rt_6mm','feat__far_rt_4mm','feat__far_rt_3mm',
 'feat__far_correct_16mm','feat__far_correct_10mm','feat__far_correct_6mm','feat__far_correct_4mm','feat__far_correct_3mm',
 'feat__far_blur_16mm','feat__far_blur_10mm','feat__far_blur_6mm','feat__far_blur_4mm','feat__far_blur_3mm'
]

class PhaseDSklearnPipelineAdapter(ModelAdapter):
    adapter_id = 'phaseD_sklearn_pipeline'
    model_family = 'sklearn_pipeline'

    def __init__(self):
        self.model = None
        self.manifest_entry = None
        self.expected_features: List[str] = FEAT36.copy()
        self.task = None

    def load_model(self, config: dict) -> None:
        path = Path(config['artifact_path'])
        if not path.exists():
            raise AdapterError('ARTIFACT_MISSING', f'Artifact missing: {path}')
        actual = sha256_file(path)
        expected = config.get('sha256')
        if expected and actual != expected:
            raise AdapterError('ARTIFACT_HASH_MISMATCH', 'SHA256 mismatch', {'expected': expected, 'actual': actual})
        obj = joblib.load(path)
        if not hasattr(obj, 'named_steps'):
            raise AdapterError('UNSUPPORTED_MODEL_CLASS', f'Expected sklearn Pipeline, got {type(obj).__name__}')
        imp = obj.named_steps.get('imp')
        fn = list(imp.feature_names_in_) if imp is not None and hasattr(imp, 'feature_names_in_') else None
        if fn is None:
            raise AdapterError('MAPPING_NOT_VERIFIED', 'Pipeline missing feature_names_in_')
        if fn != config.get('feature_names', fn):
            raise AdapterError('SCHEMA_ORDER_MISMATCH', 'Manifest feature names do not match artifact', {'artifact': fn, 'manifest': config.get('feature_names')})
        self.expected_features = fn
        est = list(obj.named_steps.values())[-1]
        est_name = type(est).__name__
        task = 'classification' if ('Classifier' in est_name or 'LogisticRegression' in est_name) else 'regression'
        if config.get('task') and config['task'] != task:
            raise AdapterError('MAPPING_NOT_VERIFIED', f'Task mismatch: manifest={config.get("task")} artifact={task}')
        self.task = task
        self.model = obj
        self.manifest_entry = config

    def validate_input(self, request: dict) -> ValidationResult:
        errs=[]; warns=[]
        if not isinstance(request, dict):
            return ValidationResult(False, [AdapterError('SCHEMA_DTYPE_INVALID','request must be dict')])
        feats = request.get('features')
        if not isinstance(feats, dict):
            errs.append(AdapterError('SCHEMA_MISSING_COLUMN','features dict required'))
            return ValidationResult(False, errs, warns)
        missing=[c for c in self.expected_features if c not in feats]
        extra=[c for c in feats.keys() if c not in self.expected_features]
        if missing: errs.append(AdapterError('SCHEMA_MISSING_COLUMN', f'Missing: {missing}', {'missing':missing}))
        if extra: errs.append(AdapterError('SCHEMA_EXTRA_COLUMN', f'Extra: {extra}', {'extra':extra}))
        if errs: return ValidationResult(False, errs, warns)
        # dtype/finite check - allow NaN because imputer exists, but reject inf/non-numeric
        for k in self.expected_features:
            v=feats[k]
            if v is None or (isinstance(v,float) and np.isnan(v)):
                continue
            try:
                fv=float(v)
            except Exception:
                errs.append(AdapterError('SCHEMA_DTYPE_INVALID', f'Non-numeric value for {k}'))
                break
            if not np.isfinite(fv):
                errs.append(AdapterError('SCHEMA_DTYPE_INVALID', f'Non-finite value for {k}'))
                break
        return ValidationResult(len(errs)==0, errs, warns, normalized={'features':feats})

    def transform_features(self, validated_input: dict) -> FeatureBundle:
        feats=validated_input['features']
        X=pd.DataFrame([{k: feats.get(k) for k in self.expected_features}])
        X=ensure_columns_exact(X, self.expected_features)
        # numeric coercion; keep NaN for imputer
        for c in self.expected_features:
            X[c]=pd.to_numeric(X[c], errors='coerce')
        return FeatureBundle(X=X, feature_names=self.expected_features.copy(), schema_id='phaseD_feat36_v1')

    def predict_regression(self, features: FeatureBundle) -> Optional[RegressionOutput]:
        if self.task != 'regression': return None
        pred=float(self.model.predict(features.X)[0])
        if not np.isfinite(pred):
            raise AdapterError('PREDICTION_NONFINITE','Non-finite regression prediction')
        return RegressionOutput(sphere_d_mean=pred, sphere_d_std=None, ci_low=None, ci_high=None, supported=True,
                                warnings=['std/CI not available for single sklearn artifact; no fabrication'])

    def predict_classification(self, features: FeatureBundle) -> Optional[ClassificationOutput]:
        if self.task != 'classification': return None
        if not hasattr(self.model,'predict_proba'):
            raise AdapterError('UNSUPPORTED_MODEL_CLASS','Classifier missing predict_proba')
        p=float(self.model.predict_proba(features.X)[0,1])
        if not np.isfinite(p) or p<0 or p>1:
            raise AdapterError('PREDICTION_NONFINITE','Invalid probability')
        label='Myopia' if p>=0.5 else 'Normal'
        return ClassificationOutput(p_myopia=p, p_myopia_std=None, threshold=0.5, label_by_probability=label,
                                    label_by_sphere_cutoff=None, cutoff_d=FROZEN_CUTOFF_D, supported=True,
                                    warnings=['p_myopia_std not available for single artifact; no fabrication'])
