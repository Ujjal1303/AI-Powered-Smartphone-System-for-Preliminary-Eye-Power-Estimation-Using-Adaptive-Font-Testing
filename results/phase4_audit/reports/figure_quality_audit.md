# Figure Quality Audit

## Verdict: **PASS WITH MINOR ISSUES**

## File checks
- 19 figure subjects × PNG+PDF = 38 files present, non-empty, readable.
- PNG dimensions 1400-2800px wide (300 DPI at 4.7-9.3 in). Publication-acceptable for most panels; some multi-panel figures could be exported wider.

## Scientific/content checks
| Figure | Verdict | Notes |
|---|---|---|
| 01_fold_participant_eye_distribution | PASS | Descriptive; n clear by axis; source fold assignment. |
| 02_myopia_normal_distribution | PASS | Uses -0.50D label; descriptive. |
| 03_sphere_histogram | PASS | Shows cutoff line; units D. |
| 04_age_histogram | PASS | Participant-level age; n=149. |
| 05_feature_correlation_heatmap | PASS | Descriptive; includes sphere column—appropriate as EDA, not model input. |
| 06_pred_vs_actual_regression | PASS | OOF predictions only; identity line present. |
| 07_residual_distributions | PASS | OOF residuals. |
| 08_absolute_error_distributions | PASS | OOF absolute errors. |
| 09_regression_mae_comparison | PASS | Fold mean±SD; n/folds implied. Add explicit N in caption. |
| 10_regression_r2_comparison | PASS WITH MINOR ISSUES | R² fold mean can be confusing with pooled R²; caption should state fold-mean definition. |
| 11_roc_curves | PASS | OOF ROC; AUC in legend. |
| 12_pr_curves | PASS WITH MINOR ISSUES | Baseline PR-AUC equals prevalence; add baseline/prevalence context. |
| 13_confusion_matrices | PASS | OOF; labels Normal/Myopia. Axis tick labels could be clearer (True/Pred). |
| 14_calibration_curves | PASS | OOF probabilities; quantile bins. |
| 15_uv1_vs_uv2_comparison | PASS WITH MINOR ISSUES | Shows means/SD; should include p/CI annotation from paired test. |
| 16_foldwise_performance | PASS | OOF per fold. |
| 17_feature_importance_reg/cls | PASS WITH MINOR ISSUES | Supported tree models only; based on saved fold artifacts; caption must warn importance != causal. |
| 18_bootstrap_ci_plots | PASS | Participant bootstrap 95% CI. |

## Required corrections
- No scientifically incorrect figures requiring regeneration for data errors. Minor caption/context improvements recommended (create corrected captions/versions in `corrected_figures/` if manuscript figures needed).
