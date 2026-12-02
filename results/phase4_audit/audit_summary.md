# Phase 4 Audit Summary

**Overall: PASS WITH MINOR ISSUES** (2026-11-28T04:15:24)

- Inventory: 338 files inventoried with hashes.
- Predictions: 4074 rows verified, 0 duplicates, 0 fold mismatch, 0 participant leakage.
- Metrics: 105/105 recalculated fold metrics match Phase 3.
- Best regression MAE (observed): UV2 0.6114±0.0835 D.
- Best classification F1 (observed): Random Forest 0.9378±0.0241; best ROC-AUC UV2 0.9791±0.0088.
- UV1 vs UV2: not statistically significant (Reg MAE p=0.126; Cls Acc p≈0.976).
- Issues: unstable R² paired stats, baseline PR-AUC context, minor p-value reporting/tie-handling, small-cohort/external-validation limits.
- Outputs: `results/phase4_audit/` reports, recalculated workbooks, manifests, corrected tables.
