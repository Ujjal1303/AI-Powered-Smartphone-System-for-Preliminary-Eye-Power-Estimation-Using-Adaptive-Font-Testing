# Figure Quality Check

| Figure | Exists | Current-data verified | Publication-ready | Issues | Action |
|---|---:|---:|---:|---|---|
| figures/calibration_curves.png | Yes | Partial (metrics recomputed) | No | No bin counts/CIs/label definition; historical pipeline | Regenerate from verified CV OOF with Brier/ECE/bin n/CI |
| figures/age_stratified_mae.png | Yes (name variant) | Partial | No | Only narrow age range; missing sample counts by bin; 31+ absent in data | Regenerate with available bins and n; no invented bins |
| figures/feature_correlation_heatmap.png | Yes | Yes (correlations checked) | Maybe after restyle | Needs method note on deterministic age-derived features and multicollinearity | Regenerate with clear annotation and 300 DPI |
| figures/nn_loss_curve.png | Yes (variant) | Partial | No | Historical run context unclear; overfitting/early-stop annotation needed | Regenerate from logged history with best epoch |
| figures/nn_training_history.png | Yes | Partial | No | Same as above | Regenerate/annotate |
| figures/pred_vs_actual_linear_regression.png | Yes | Yes for metrics; figure historical | No | R2 discrepancy due to old reporting; positive predictions possible | Regenerate with fold-mean/pooled labels and physical bounds note |

## Required publication figure standards
- 300+ DPI PNG and vector PDF.
- Consistent font/sizing/colorblind-safe palette.
- Axes units, sample size (n participants/eyes), split protocol, cutoff definition.
- Error bars/CI where supported; no selective omission of weaker models.
- Reproducible script path and input data hash/version in caption/manifest.
