# Phase H1 Prediction Pipeline Gap Analysis

## Scope
Read-only audit of `integrated_app/` HTML v3 prediction pipeline vs Phase D clean-restart model artifacts. No files modified outside `experiments/full_dataset_clean_restart_v2/phase_h1_readiness_audit/`.

## Current HTML v3 Pipeline
1. Frontend (`templates/index.html`) collects participant/session data, builds payload `{participant_id, age, eyes, correct_format, schema_version}` and POSTs `/api/predict`.
2. Flask (`app.py`) validates payload via `validation.py`, normalizes request, computes features via `app_feature_engineering.build_feature_df`.
3. `InferenceService` loads Phase 3 fold artifacts from `integrated_app/models/artifacts/fold{1..5}/{reg,cls}/...` at startup.
4. Prediction uses UV2 reg primary + RF cls primary + UV2 cls secondary; returns mean/std, CI, risk, warnings.
5. Frontend renders prediction; research-only disclaimer present.

## Phase D Artifacts (observed)
- Location: `experiments/full_dataset_clean_restart_v2/models/` (60 joblib files: fold1-5/final for reg/cls UV1,UV2,Ridge,RandomForest,XGB).
- UV1: `uv_model.UVModel`, views near/far/full over 11 base + 4 uv gap features.
- UV2: `uv_model_v2.HybridUV2`, 31 feature cols (11 base + 4 gaps + 7 near ff + 7 far ff + 7 own-minus-ff), extra_ff False in inspected fold, learners ridge/et/xgb/rf/cat.
- RF: sklearn `Pipeline(imputer+RandomForestClassifier/Regressor)`, 36 `feat__*` feature names.
- Ridge/XGB: present but not inspected deeply here; expected sklearn-style estimators/pipelines.

## Blocking Gaps
| Gap | Severity | Detail |
|---|---|---|
| Artifact format mismatch | BLOCKER | App loader expects Phase 3 dict wrappers (`model` or `wrapper.estimator/transform`) and specific fold path/naming (`fold{n}/reg/UV2.joblib`, `fold{n}/cls/Random_Forest.joblib`). Phase D uses `fold{n}_reg_UV1.joblib` etc.; RF is direct Pipeline, not wrapper dict. |
| Feature schema mismatch | BLOCKER | App/Phase 3 UV uses 11 FEATURE_COLS + raw pass-through. Phase D RF requires 36 `feat__*` columns. Phase D UV2 expects 31 cols including fellow-eye ff/own-minus-ff; current app computes 11 base + raw only. |
| Model selection/promotion not approved | BLOCKER | Phase D best reg UV1, best cls RF by selected metrics, but Phase F has PASS WITH LIMITATIONS; no promotion decision; PID320 unresolved; no clinical validation. |
| Runtime dependency uncertainty | HIGH | UV2 learners include `cat`; requirements not pinned for Phase D package; pickle/joblib compatibility unverified against training env. |
| Ensemble strategy undefined | HIGH | App currently uses 5-fold mean ensemble. Phase D has fold and final models; final-model deployment semantics differ from fold OOF evaluation. |
| Contract/versioning gap | HIGH | No Phase D model package metadata/MANIFEST for app consumption; no schema version adapter. |
| Endpoint/output contract drift | MEDIUM | Current response includes Phase 3-specific fields (`model_version`, `deployment_readiness`, UV2 CI). Any new model must map outputs carefully without overclaiming. |
| Validation/safety | MEDIUM | Existing validation is good baseline but must be rechecked against Phase D expected ranges/preprocessing and single-eye/fellow-eye behavior. |

## Non-Blocking / Manageable
- Flask/Waitress/UI shell reusable.
- Payload capture and `/api/predict` route shape reusable with adapter.
- Feature engineering module already computes 11 base features and slopes; extendable.

## Readiness Conclusion
**NOT READY** for direct drop-in replacement of integrated_app models with Phase D artifacts. A controlled adapter/packaging layer is required, plus explicit promotion approval and validation.
