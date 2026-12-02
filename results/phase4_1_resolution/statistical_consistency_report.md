# Statistical Consistency Report

## UV1 vs UV2 paired participant-level comparison (OOF, n=149 participants)

| Task | Metric | Mean diff UV1-UV2 | 95% CI | Phase 3 reported p | Recalc (zero_method=wilcox) | Pratt | Zeros-dropped | Nonzero diffs |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| reg | MAE | 0.016558 | [-0.035655,0.067103] | 0.331 | 0.126414 | 0.126414 | 0.126414 | 149 |
| cls | Accuracy | 0.000000 | [-0.030285,0.033557] | 1.000 | 0.975892 | 0.808950 | 1.000000 | 15 |

## Harmonization decision
- **Preserve original Phase 3 p-values**: reg p=0.331, cls p=1.0.
- **Documented consistent updated value**: use SciPy Wilcoxon signed-rank, `zero_method='wilcox'`, `correction=False`, two-sided (same method family as Phase 3). Recalculated: reg p=0.126414, cls p=0.975892.
- **Classification discrepancy explanation**: 134/149 participant accuracy differences are exactly zero; only 15 nonzero. Phase 3 reported p=1.0 (likely rounded/conservative reporting or different zero/tie handling), while standard SciPy zero_method='wilcox' yields p=0.975892. Pratt gives 0.809; zeros-dropped gives 1.0. All methods agree: **not statistically significant**.
- **Reporting rule**: report p=0.976 (Wilcoxon signed-rank, zero_method='wilcox', two-sided, n=149, 15 nonzero differences), with CI [-0.0303,0.0336]. Do not claim significance.

## Participant-level R² paired statistics
- Phase 3 included participant-level R² paired rows with NaN/extreme CIs (e.g. mean diff -49.37, CI [-119.67,-1.82], NaNs). This is **mathematically inappropriate/unstable**: R² at per-participant level is undefined or extreme when participant has few eyes or near-constant true values.
- **Action**: flag as NOT SUPPORTED for inference; exclude from corrected statistical comparison. Use MAE/RMSE/MedianAE/within-thresholds for participant-level paired regression comparisons.
