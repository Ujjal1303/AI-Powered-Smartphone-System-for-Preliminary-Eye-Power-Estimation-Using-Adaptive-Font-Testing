# Figure Caption Corrections (Phase 4.1)

All figures in `results/phase3_full_run1/figures/` are OOF/descriptive only unless noted. Corrections below should be applied in manuscript captions; originals preserved.

| Figure | Corrected caption guidance |
|---|---|
| 01_fold_participant_eye_distribution | Participant/eye counts per outer fold in MAX_VALID_INDEPENDENT (n=149 participants, 291 eyes, 5-fold StratifiedGroupKFold, participant-grouped). |
| 02_myopia_normal_distribution | Myopia (sphere <= -0.50 D) vs normal eye counts by outer fold (total 190/101 eyes). |
| 03_sphere_histogram | Eye-level sphere distribution (n=291 eyes); dashed line at -0.50 D myopia cutoff. |
| 04_age_histogram | Participant-level age distribution (n=149 participants). |
| 05_feature_correlation_heatmap | Pearson correlation of 11 baseline features and sphere (n=291 eyes). Descriptive EDA; sphere not used as model input. |
| 06_pred_vs_actual_regression | Out-of-fold predicted vs actual sphere by model (n=291 eyes, 5 outer folds). Diagonal is identity line; units D. |
| 07_residual_distributions | OOF residual (predicted-actual, D) distributions by regression model (n=291 eyes). |
| 08_absolute_error_distributions | OOF absolute error (D) distributions by regression model (n=291 eyes). |
| 09_regression_mae_comparison | Regression MAE by model: fold mean ± SD over 5 outer folds (n=291 eyes total OOF). |
| 10_regression_r2_comparison | Regression R² by model: fold mean ± SD over 5 outer folds (n=291 eyes). Report pooled OOF R² separately; fold-mean R² can differ. |
| 11_roc_curves | OOF ROC curves for classification models (n=291 eyes; 190 myopia, 101 normal; positive=myopia). AUC shown in legend. |
| 12_pr_curves | OOF precision-recall curves (n=291 eyes; prevalence=0.653). Baseline_majority PR-AUC≈prevalence for constant predictions; not discriminative. |
| 13_confusion_matrices | OOF confusion matrices (n=291 eyes, -0.50 D cutoff). Rows=true [Normal,Myopia], cols=pred [Normal,Myopia]. |
| 14_calibration_curves | OOF calibration curves (quantile bins, n=291 eyes). |
| 15_uv1_vs_uv2_comparison | UV1 vs UV2 fold mean±SD. Add paired participant-level test: reg MAE diff 0.0166 [95% CI -0.0357,0.0671], p=0.126; cls Acc diff 0.0000 [-0.0303,0.0336], p=0.976 (n=149 participants). |
| 16_foldwise_performance | Per-outer-fold OOF performance (5 folds, n=291 eyes total). |
| 17_feature_importance_reg/cls | Mean feature importance over 5 saved outer-fold RF/XGB models (n=291 eyes). Association/importance only; not causal. |
| 18_bootstrap_ci_plots | Participant-level bootstrap 95% CIs (2000 resamples, n=149 participants). |
