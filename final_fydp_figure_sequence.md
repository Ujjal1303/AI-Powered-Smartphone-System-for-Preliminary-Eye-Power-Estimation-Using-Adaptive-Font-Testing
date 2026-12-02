# Final FYDP Figure Sequence (Recommended)

Generated (UTC): 2026-11-28T17:14:33Z

Evidence gate: only figures supported by Phase 13 verified frozen OOF results or verified protocol/data artifacts. Legacy/PRIMARY historical figures are excluded from primary claims unless regenerated from frozen -0.50D sources. No clinical validation claim.

| Section | ID | Figure/Table | Source path | Status | Rationale |
|---|---|---|---|---|---|
| 1. Overall system architecture | F1 | System architecture diagram (HTML app + Flask API + Waitress + model artifacts + prediction workflow) | `TO BE GENERATED (no verified architecture figure found)` | NEEDS_GENERATION | Required for FYDP; must show eye-level prediction unit, fellow-eye handling, frozen artifact loading, and no clinical-validation claim. |
| 2. Research workflow | F2 | End-to-end research workflow diagram | `TO BE GENERATED (no verified Mermaid/diagram found)` | NEEDS_GENERATION | Should summarize data collection→preprocessing→reconciliation→feature engineering→nested CV→evaluation→deployment reproducibility. |
| 3. Dataset preparation | F3 | Exclusion/funnel and cohort summary | `results/figures/01_exclusion_funnel.png (+pdf if available)` | APPROVED_WITH_CAPTION_CORRECTION | Use only after verifying counts against frozen cohort: 149 participants, 291 eyes, 190 myopia/101 normal @ -0.50D. |
| 3. Dataset preparation | F4 | Class balance / sphere distribution | `results/phase3_full_run1/figures/02_myopia_normal_distribution.png; results/phase3_full_run1/figures/03_sphere_histogram.png` | APPROVED_WITH_CAPTION_CORRECTION | Phase 3 frozen -0.50D EDA figures; captions must state n and cutoff. |
| 4. Data reconciliation | F5 | Duplicate/content reconciliation summary | `results/figures/22_dup_content_cluster_distribution.png; results/tables/duplicate_cluster_review.xlsx` | APPROVED_WITH_CAPTION_CORRECTION | Include 45 same-participant L/R duplicates, 90 rows, not cross-participant leakage; no deletion. |
| 5. Feature engineering | F6 | Feature correlation heatmap / distributions | `results/phase3_full_run1/figures/05_feature_correlation_heatmap.png; optional results/figures/05_feature_distributions.png` | APPROVED_WITH_CAPTION_CORRECTION | Descriptive only; no target leakage. Use Phase 3 figure as primary. |
| 6. UV1 and UV2 model architecture | F7 | UV1 vs UV2 architecture diagram including fellow-eye features | `TO BE GENERATED` | NEEDS_GENERATION | Must accurately represent eye-level prediction, participant-grouped splitting, fellow-eye lookup within split, UV1/UV2 differences; verify against code/protocol. |
| 7. Nested cross-validation | F8 | Fold participant/eye distribution and foldwise design | `results/phase3_full_run1/figures/01_fold_participant_eye_distribution.png; results/phase3_full_run1/figures/16_foldwise_performance.png` | APPROVED_WITH_CAPTION_CORRECTION | State StratifiedGroupKFold 5 outer/5 inner, participant_id grouping, seed 42. |
| 8. Regression results | F9 | Predicted vs actual (regression) | `results/phase3_full_run1/figures/06_pred_vs_actual_regression.png` | APPROVED_WITH_CAPTION_CORRECTION | OOF, n=291 eyes; units D; diagonal identity. |
| 8. Regression results | F10 | Residual/absolute error distributions | `results/phase3_full_run1/figures/07_residual_distributions.png; results/phase3_full_run1/figures/08_absolute_error_distributions.png` | APPROVED_WITH_CAPTION_CORRECTION | OOF residuals/abs errors in diopters. |
| 8. Regression results | F11 | Regression MAE and R² comparison | `results/phase3_full_run1/figures/09_regression_mae_comparison.png; results/phase3_full_run1/figures/10_regression_r2_comparison.png` | APPROVED_WITH_CAPTION_CORRECTION | Report fold mean±SD across 5 outer folds; do not mix pooled OOF. |
| 8. Regression results | F12 | UV1 vs UV2 key-metric comparison with uncertainty | `results/phase3_full_run1/figures/15_uv1_vs_uv2_comparison.png; results/phase3_full_run1/figures/18_bootstrap_ci_plots.png` | APPROVED_WITH_CAPTION_CORRECTION | Use Phase 13-verified stats; exclude participant-level R2 inferential claim; report p/method/n_nonzero in caption/table. |
| 9. Classification results | F13 | ROC and PR curves | `results/phase3_full_run1/figures/11_roc_curves.png; results/phase3_full_run1/figures/12_pr_curves.png` | APPROVED_WITH_CAPTION_CORRECTION | OOF, positive=myopia, threshold context -0.50D; Baseline_majority PR-AUC equals prevalence caveat. |
| 9. Classification results | F14 | Confusion matrices | `results/phase3_full_run1/figures/13_confusion_matrices.png` | APPROVED_WITH_CAPTION_CORRECTION | Label [[TN,FP],[FN,TP]], pooled OOF or clearly stated aggregation; n=291. |
| 9. Classification results | F15 | Calibration curves | `results/phase3_full_run1/figures/14_calibration_curves.png` | APPROVED_WITH_CAPTION_CORRECTION | OOF calibration; report Brier in table/caption. |
| 10. Feature importance | F16 | Feature importance (reg/cls) | `results/phase3_full_run1/figures/17_feature_importance_reg.png; results/phase3_full_run1/figures/17_feature_importance_cls.png` | APPROVED_WITH_CAPTION_CORRECTION | Supported tree models only, as per generator; do not overinterpret as causal. |
| 11. Residual analysis | F17 | Residual analysis supplement (optional) | `results/phase3_full_run1/figures/07_residual_distributions.png` | DUPLICATE_IN_SEQUENCE | Already covered in F10; include once. |
| 12. HTML application architecture | F18 | HTML app + API + artifact loading architecture | `TO BE GENERATED` | NEEDS_GENERATION | Must be grounded in integrated_app code; no clinical-validation claim. |
| 13. Deployment workflow | F19 | Deployment/reproducibility workflow | `TO BE GENERATED` | NEEDS_GENERATION | Can include Phase 12 reproducibility evidence (70/70 fold-model, 23/23 inference tests) as software reproducibility only. |
| 14. Limitations | F20 | Limitations/validity summary graphic (optional) | `TO BE GENERATED` | NEEDS_GENERATION | Must state no genuine clinical validation, -0.50D frozen cutoff, duplicate L/R pairs, small n=149/291, internal CV only. |

## Exclusions (do not use as final evidence)

- `figures/*` legacy UV v1/v2/full-report images: historical split/cutoff/holdout context, not Phase 13 frozen -0.50D authoritative.
- `results/figures/primary_09-19*`: historical PRIMARY/v3 diagnostics; regenerate from Phase 3 frozen OOF if needed.
- `results/model_audit/*` figures/tables: historical -0.25D/holdout context.
- Any figure implying clinical validation or using deployment regression tests as clinical evidence.

## Caption requirements for all included figures

- State n participants / n eyes, data split (outer-test OOF/fold), cutoff -0.50D where relevant, positive class=myopia.
- Label aggregation as fold mean±SD or pooled OOF; never mix.
- For UV1 vs UV2, report Wilcoxon method, two-sided, zero_method='wilcox', n and n_nonzero; do not claim participant-level R2/AUC Wilcoxon.
- Baseline_majority PR-AUC equals prevalence; not discrimination.