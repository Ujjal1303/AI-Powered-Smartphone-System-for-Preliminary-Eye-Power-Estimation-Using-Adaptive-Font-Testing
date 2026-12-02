# PHASE H3 — Actual Prediction Testing Report

Generated: 2026-11-29T04:23:26
Mode: staging-only actual inference via H2 adapters. No retraining, no model/HTML/prod modification, no public server, no promotion.

## Integrity
- Baseline protected files: 131. Missing: 0. Changed: 2. No protected files changed: False.
- Outputs only in `experiments/full_dataset_clean_restart_v2/phase_h3_prediction_testing/`.

## Test data
- Canonical fold assignments: `fold_assignments.csv` (291 rows, 5 folds). Phase D fold models used by matching `foldN` to `outer_fold`.
- PID 320 OD unresolved remains SKIPPED (`not_in_canonical_population` in reg/cls canonical populations). No fabrication.

## Inference summary (Phase D fold models)
- Total prediction rows: 2910 (50 fold models x 291 canonical test records; reg/cls presence handled per population).
- OK: 2272, REJECTED: 118, ERROR: 510, SKIPPED: 10.
- **UV2 failure**: all UV2 fold reg/cls cases ERROR `KeyError: 'participant_id'` from `uv_model_v2.build_v2_features`/`predict_full` runtime path despite adapter supplying `participant_id/eye`; runtime contract unresolved. UV2 also had rejected fellow-eye/non-finite cases where genuine fellow-eye features unavailable.
- **UV1/sklearn pipelines**: loaded and produced predictions where schema valid; rejections mainly `SCHEMA_DTYPE_INVALID` for non-finite required inputs (no fabrication).

## Eye-wise / reproducibility
- Eye-wise audit: `eye_wise_prediction_audit.csv`.
- Reproducibility: 38/40 PASS exact; 2 RF classifier cases FAIL by 1e-16/2.2e-16 floating-point noise (`prediction_reproducibility_audit.csv`).

## Performance (pooled OOF over OK cases; fold mean±SD in metrics CSVs)
- Regression best by pooled MAE among OK Phase D models: see `regression_prediction_metrics.csv`.
- Classification best among OK Phase D models: see `classification_prediction_metrics.csv`.
- Comparison to Phase 3/PRIMARY uses preserved `primary_vs_new_model_comparison.csv` (copied to `phase3_phaseD_prediction_comparison.csv`); full Phase 3 fold OOF rerun not executed in H3 staging.

## Decision
- No model promotion. UV2 not technically ready due runtime failure. UV1/sklearn adapters technically produced staging predictions with schema/response checks, but scientific/operational blockers remain (Phase F limitations, PID320 unresolved, no external/prospective clinical validation, no robust superiority claim).
