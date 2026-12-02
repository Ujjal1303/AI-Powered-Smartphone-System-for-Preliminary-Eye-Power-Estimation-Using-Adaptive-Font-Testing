from __future__ import annotations
from pathlib import Path
from typing import Optional
import sys
import numpy as np
from .base import ModelAdapter, AdapterError, ValidationResult, FeatureBundle, RegressionOutput, ClassificationOutput, FROZEN_CUTOFF_D

class Phase3EnsembleAdapter(ModelAdapter):
    """Staging wrapper around existing Phase 3 InferenceService. Read-only; no production changes."""
    adapter_id = 'phase3_ensemble_fallback'
    model_family = 'phase3_ensemble'

    def __init__(self, repo_root: Path):
        self.repo_root = Path(repo_root)
        self.service = None

    def load_model(self, config: dict) -> None:
        integrated = self.repo_root / 'integrated_app'
        src = integrated / 'models' / 'source'
        for p in [str(integrated), str(src)]:
            if p not in sys.path:
                sys.path.insert(0, p)
        try:
            from inference_service import InferenceService
        except Exception as e:
            raise AdapterError('UNSUPPORTED_MODEL_CLASS', f'Cannot import Phase 3 InferenceService: {e}')
        self.service = InferenceService()

    def validate_input(self, request: dict) -> ValidationResult:
        # Phase 3 service has its own validation path in app; here we require a built feature df in request.
        if not isinstance(request, dict) or 'feature_df' not in request:
            return ValidationResult(False, [AdapterError('SCHEMA_MISSING_COLUMN','feature_df required for Phase3EnsembleAdapter staging wrapper')])
        return ValidationResult(True, normalized={'feature_df': request['feature_df']})

    def transform_features(self, validated_input: dict) -> FeatureBundle:
        df = validated_input['feature_df']
        return FeatureBundle(X=df, feature_names=list(df.columns), schema_id='phase3_existing', meta={'passthrough':True})

    def predict_regression(self, features: FeatureBundle) -> Optional[RegressionOutput]:
        return None

    def predict_classification(self, features: FeatureBundle) -> Optional[ClassificationOutput]:
        return None

    def predict(self, feature_df):
        if self.service is None:
            raise AdapterError('MAPPING_NOT_VERIFIED','Phase3 service not loaded')
        out = self.service.predict(feature_df)
        out['adapter_id'] = self.adapter_id
        out['model_backend'] = 'phase3_ensemble_fallback'
        out['staging'] = True
        out['cutoff_d'] = FROZEN_CUTOFF_D
        return out
