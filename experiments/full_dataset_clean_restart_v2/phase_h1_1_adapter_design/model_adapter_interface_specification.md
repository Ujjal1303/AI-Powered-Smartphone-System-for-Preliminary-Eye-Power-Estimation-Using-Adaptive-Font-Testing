# Model Adapter Interface Specification (H1.1)

## Status
Design-only. No implementation.

## Principles
- Phase 3 default preserved; Phase D staging opt-in only.
- Explicit schema mapping; fail closed on mismatch.
- No fabrication of measurements, fellow-eye features, CI, or uncertainty.
- Frozen `MYOPIA_CUTOFF = -0.50D`.

## Interface
```text
load_model(config) -> None
validate_input(request) -> ValidatedInput | ValidationError
transform_features(validated_input) -> FeatureBundle | ValidationError
predict_regression(features) -> RegressionOutput | None
predict_classification(features) -> ClassificationOutput | None
format_response(reg, cls, context) -> dict
health() -> dict
```

## Method contracts
### load_model
- Verify manifest entry: model_id, family, task, artifact_paths, sha256, size, class/module, feature_schema_id, cutoff_d, ensemble/final.
- Reject hash/size/class mismatch, missing deps, unsupported format.

### validate_input
- Reuse existing payload checks; add model-specific requiredness/missingness.
- Enforce correct_format ambiguity rule; no coercion of 0/1 ambiguity.

### transform_features
- Name-based mapping only; exact required columns/order/count per schema.
- Extra cols: reject unless allowlisted. Missing required: reject. Wrong dtype/range: reject.
- No fabricated fellow-eye/raw values; use only verified model-native fallback and emit warning.

### predict_regression
- Output `sphere_d_mean` in D. Optional `sphere_d_std`, `ci_low/ci_high` only if genuinely supported.

### predict_classification
- Output `p_myopia` in [0,1], `label_by_probability`, `label_by_sphere_cutoff` when sphere available, `threshold`, `cutoff_d=-0.50`.

### format_response
- Preserve existing required API keys used by UI. Additive metadata allowed: `adapter_id, model_backend, staging, model_artifact_hashes, uncertainty_supported, ci_supported, promotion_status`.

## Required adapters
| Adapter | Models | Schema |
|---|---|---|
| Phase3EnsembleAdapter | current Phase 3 UV2/RF/UV2 | existing 11 FEATURE_COLS + raw pass-through |
| PhaseDUV1Adapter | Phase D UV1 fold/final | 11 base + 4 uv gaps; UV1 views |
| PhaseDUV2Adapter | Phase D UV2 fold/final | 31 feature_cols_ incl fellow-eye ff/own_minus_ff |
| PhaseDSklearnPipelineAdapter | Phase D RF/Ridge/XGB/LogReg | 36 feat__ columns |

## Errors
`SCHEMA_MISSING_COLUMN, SCHEMA_EXTRA_COLUMN, SCHEMA_ORDER_MISMATCH, SCHEMA_DTYPE_INVALID, MAPPING_NOT_VERIFIED, ARTIFACT_HASH_MISMATCH, UNSUPPORTED_MODEL_CLASS, PREDICTION_NONFINITE, OUTPUT_CONTRACT_VIOLATION`.
