# Table Verification Report

## Verdict: **PASS WITH MINOR ISSUES**

## Reconciliation
- Recalculated regression/classification fold-mean metrics match Phase 3 tables for 105/105 comparisons (`table_audit/metric_reconciliation.csv`).
- Prediction counts, fold assignments, target definitions, and artifact checks verified.

## Issues
| Table | Verdict | Issue |
|---|---|---|
| metrics_fold_mean_std / final comparison | PASS | Matches recalculation. |
| participant_bootstrap_ci | PASS WITH MINOR ISSUES | Participant-level metrics appropriate; R² bootstrap at participant level can be unstable/NaN for constant-true small groups. |
| paired_uv1_vs_uv2 | PASS WITH MINOR ISSUES | Reg MAE diff/p reproduced; cls p reported as 1.0 in Phase 3 vs 0.976 recalculated (tie-handling). R² paired row has extreme invalid values; exclude. |
| statistical_comparison.xlsx | NEEDS CORRECTION | Contains R² paired row with NaN/huge CI due to participant-level R² instability. Corrected version created. |
| participant_error_analysis.xlsx | PASS | Reopenable; values consistent with OOF predictions. |
| dataset/fold distribution tables | PASS | Consistent with frozen dataset/folds. |

Corrected tables saved under `results/phase4_audit/corrected_tables/`.
