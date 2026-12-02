from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import hashlib
from pathlib import Path
import pandas as pd

FROZEN_CUTOFF_D = -0.50

class AdapterError(Exception):
    def __init__(self, code: str, message: str, details: Optional[dict]=None):
        super().__init__(f"{code}: {message}")
        self.code=code; self.message=message; self.details=details or {}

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
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1024*1024), b''): h.update(chunk)
    return h.hexdigest()

def ensure_columns_exact(X: pd.DataFrame, expected: List[str], allow_extra: bool=False) -> pd.DataFrame:
    cols=list(X.columns); missing=[c for c in expected if c not in cols]; extra=[c for c in cols if c not in expected]
    if missing: raise AdapterError('SCHEMA_MISSING_COLUMN', f'Missing required columns: {missing}', {'missing':missing})
    if extra and not allow_extra: raise AdapterError('SCHEMA_EXTRA_COLUMN', f'Unexpected extra columns: {extra}', {'extra':extra})
    return X.loc[:, expected].copy()
