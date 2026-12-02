# Publication Readiness Report

## Verdict: **PASS WITH MINOR ISSUES**

## Ready
- OOF prediction integrity, leakage controls, fold separation, metric recalculations, artifact verification.
- Regression/classification comparison tables with fold mean±SD and pooled metrics.
- Paired UV1-vs-UV2 non-significance properly supported.

## Required before manuscript submission
1. Report fold-mean and pooled metrics clearly; avoid ambiguous R² reporting.
2. Correct/remove unstable participant-level R² paired statistics.
3. Add prevalence/baseline context for Baseline_majority PR-AUC and sensitivity.
4. Add explicit n/fold definitions and OOF-source captions to figures.
5. State limitations: small cohort (149/291), no external/prospective validation, no clinical validation, cross-validation only.
6. Resolve p-value reporting inconsistency for cls UV1-vs-UV2 (0.976 vs 1.0) by documenting Wilcoxon tie handling.
7. Confirm duplicate-within-participant identical eye rows are an accepted data property or sensitivity-analyze.
