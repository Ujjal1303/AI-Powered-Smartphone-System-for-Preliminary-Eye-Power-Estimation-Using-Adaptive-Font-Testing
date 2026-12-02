# Comprehensive Phase 3 Audit Report

Generated: 2026-11-28T04:15:24
Scope: `results/phase3_full_run1/` (read-only audit). No retraining/tuning/modification.

## Overall verdict: **PASS WITH MINOR ISSUES**

| Area | Verdict |
|---|---|
| Source/artifact inventory | PASS |
| OOF prediction integrity | PASS |
| Regression metric recalculation | PASS |
| Classification metric recalculation | PASS WITH MINOR ISSUES |
| UV1 vs UV2 statistical audit | PASS WITH MINOR ISSUES |
| Feature/data leakage audit | PASS WITH MINOR ISSUES |
| Figure audit | PASS WITH MINOR ISSUES |
| Table audit | PASS WITH MINOR ISSUES |
| Scientific claims | PASS WITH MINOR ISSUES |

## Key verified findings
- 4074 OOF rows verified; 291 eyes × 14 model-task outputs; no duplicates/fold mismatches/participant overlap.
- 70/70 artifacts previously verified fresh-process equivalent (manifest evidence); audit did not modify artifacts.
- Regression best observed mean MAE: **UV2** 0.6114±0.0835 D.
- Classification best observed mean F1: **Random Forest** 0.9378±0.0241; best mean ROC-AUC: **UV2** 0.9791±0.0088 (small margin).
- UV1 vs UV2: no statistical support for superiority (Reg MAE p=0.126; Cls Acc p≈0.976, diff 0).

## Critical issues to address before manuscript
- Remove/replace unstable participant-level R² paired statistics.
- Clarify baseline PR-AUC/sensitivity as prevalence/constant-prediction artifacts.
- Harmonize cls UV1-vs-UV2 p-value reporting (tie-handling).
- Add external-validation and small-cohort limitations prominently.

## Not changed
No Phase 3 files, datasets, models, predictions, or historical outputs were modified.
