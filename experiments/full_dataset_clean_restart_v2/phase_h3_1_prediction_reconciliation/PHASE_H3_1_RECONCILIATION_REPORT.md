# PHASE H3.1 — Reconciliation Report

Generated: 2026-11-29T04:36:48
Mode: staging-only. No H2/original model/HTML/prod modification. No retraining/promotion.

## UV2 repair
- Root cause: `uv_model_v2.build_v2_features/predict_full` requires `participant_id,eye`; H2 adapter did not pass them. Adapter/runtime contract mismatch.
- Fix: `phase_h3_1_prediction_reconciliation/model_adapters/phaseD_uv2_adapter_repaired.py` supplies validated `participant_id,eye`; preserves exact 31 features/order/preprocessing; no fabrication; no model changes.
- Controlled tests: valid OD/OS pass; missing fellow-eye, missing pid, non-finite base rejected.

## Phase D reconciled inference
- Rows: 2910. OK 2782, REJECTED 118, ERROR 0, SKIPPED 10 (PID320 OD unresolved).
- UV2 now produces OK predictions where valid fellow-eye/features present; remaining rejections are schema/non-finite/fellow-eye-missing as expected.

## Failures/rejections
- See `h3_failure_root_cause_inventory.csv`. Prior H3 510 UV2 KeyErrors resolved by adapter repair. Remaining rejections are non-finite/missing required features or missing fellow-eye; 10 skips unresolved PID320 OD.

## Phase 3 vs Phase D
- Paired comparison on common canonical fold/pid/eye keys: `phase3_phaseD_paired_prediction_comparison.csv`. Coverage reported; no superiority claim.
- Regression/classification reconciled metrics: `reconciled_regression_metrics.csv`, `reconciled_classification_metrics.csv`.

## Final decision
1. UV2 repaired in staging: **YES** (adapter contract fix). 2. All models generated valid predictions where inputs valid: **YES for UV1/sklearn; UV2 yes after repair except validly rejected cases**. 3. 510 errors/118 rejections: UV2 runtime contract mismatch + non-finite/missing/fellow-eye/schema cases; 10 skipped PID320 OD unresolved. 4. Canonical records evaluated: 2782 OK rows over 2910 model-record slots. 5-7. See reconciled/paired CSVs; no robust superiority claim. 8. Technically ready for isolated HTML staging testing (after approval): UV1/sklearn and repaired UV2, with strict schema/fellow-eye/id contract and Phase 3 fallback. 9. Limitations: PID320 OD unresolved; Phase F PASS WITH LIMITATIONS; no external/prospective clinical validation; no promotion; Phase 3 full rerun parity in same harness not executed.

STOP after H3.1.
