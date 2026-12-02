from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd

FROZEN_CUTOFF_D = -0.50

class AdapterError(Exception):
    def __init__(self, code: str, message: str, details: Optional[dict]=None):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.details = details or {}

@dataclass
class ValidationResult:
    ok: bool
    errors: List[AdapterError] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    normalized: Optional[dict] = None

@dataclass
class FeatureBundle:
    X: pd.DataFrame
    feature_names: List[str]
    schema_id: str
    warnings: List[str] = field(default_factory=list)
    meta: Dict[str, Any] = field(default_factory=dict)

@dataclass
class RegressionOutput:
    sphere_d_mean: float
    sphere_d_std: Optional[float] = None
    ci_low: Optional[float] = None
    ci_high: Optional[float] = None
    supported: bool = True
    warnings: List[str] = field(default_factory=list)

@dataclass
class ClassificationOutput:
    p_myopia: float
    p_myopia_std: Optional[float] = None
    threshold: float = 0.5
    label_by_probability: str = "Normal"
    label_by_sphere_cutoff: Optional[str] = None
    cutoff_d: float = FROZEN_CUTOFF_D
    supported: bool = True
    warnings: List[str] = field(default_factory=list)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def ensure_columns_exact(X: pd.DataFrame, expected: List[str], allow_extra: bool=False) -> pd.DataFrame:
    cols = list(X.columns)
    missing = [c for c in expected if c not in cols]
    extra = [c for c in cols if c not in expected]
    if missing:
        raise AdapterError('SCHEMA_MISSING_COLUMN', f'Missing required columns: {missing}', {'missing': missing})
    if extra and not allow_extra:
        raise AdapterError('SCHEMA_EXTRA_COLUMN', f'Unexpected extra columns: {extra}', {'extra': extra})
    # reorder by name, never by position
    return X.loc[:, expected].copy()


class ModelAdapter:
    adapter_id = 'base'
    model_family = 'base'
    cutoff_d = FROZEN_CUTOFF_D

    def load_model(self, config: dict) -> None:
        raise NotImplementedError

    def validate_input(self, request: dict) -> ValidationResult:
        raise NotImplementedError

    def transform_features(self, validated_input: dict) -> FeatureBundle:
        raise NotImplementedError

    def predict_regression(self, features: FeatureBundle) -> Optional[RegressionOutput]:
        raise NotImplementedError

    def predict_classification(self, features: FeatureBundle) -> Optional[ClassificationOutput]:
        raise NotImplementedError

    def format_response(self, reg: Optional[RegressionOutput], cls: Optional[ClassificationOutput], context: dict) -> dict:
        sphere = reg.sphere_d_mean if reg else None
        label_cutoff = None
        if sphere is not None:
            label_cutoff = 'Myopia' if sphere <= self.cutoff_d else 'Normal'
        if cls is not None and label_cutoff is not None:
            cls.label_by_sphere_cutoff = label_cutoff
        resp = {
            'ok': True,
            'model_backend': context.get('model_backend', self.adapter_id),
            'adapter_id': self.adapter_id,
            'model_version': context.get('model_version'),
            'staging': bool(context.get('staging', True)),
            'cutoff_d': self.cutoff_d,
            'regression_unit': 'D',
            'n_eyes': context.get('n_eyes', 1),
            'warnings': list(context.get('warnings', [])),
            'disclaimer': 'Research screening estimate only. Not a clinical diagnosis. Staging evaluation - not promoted.',
            'results': []
        }
        for i, eye in enumerate(context.get('eyes', ['unknown'])):
            r = {
                'eye': eye,
                'eye_label': 'OD (Right)' if eye == 'right' else 'OS (Left)' if eye == 'left' else str(eye),
            }
            if reg is not None:
                r['sphere_d_mean'] = float(reg.sphere_d_mean) if i == 0 else float(reg.sphere_d_mean)
                r['sphere_d_std'] = reg.sphere_d_std
                if reg.ci_low is not None and reg.ci_high is not None:
                    r['confidence_interval_d'] = [float(reg.ci_low), float(reg.ci_high)]
                else:
                    r['confidence_interval_d'] = None
                r['regression'] = {'primary_model': context.get('model_id'), 'sphere_d_mean': r['sphere_d_mean'], 'sphere_d_std': r['sphere_d_std']}
            if cls is not None:
                r['classification'] = {
                    'primary_model': context.get('model_id'),
                    'p_myopia_mean': float(cls.p_myopia),
                    'p_myopia_std': cls.p_myopia_std,
                    'label_by_probability': cls.label_by_probability,
                    'label_by_sphere_cutoff': cls.label_by_sphere_cutoff,
                    'cutoff_d': self.cutoff_d,
                    'threshold': cls.threshold,
                }
            resp['results'].append(r)
        resp['uncertainty_supported'] = bool(reg and reg.sphere_d_std is not None) or bool(cls and cls.p_myopia_std is not None)
        resp['ci_supported'] = bool(reg and reg.ci_low is not None and reg.ci_high is not None)
        return resp

    def health(self) -> dict:
        return {'adapter_id': self.adapter_id, 'family': self.model_family, 'cutoff_d': self.cutoff_d}
