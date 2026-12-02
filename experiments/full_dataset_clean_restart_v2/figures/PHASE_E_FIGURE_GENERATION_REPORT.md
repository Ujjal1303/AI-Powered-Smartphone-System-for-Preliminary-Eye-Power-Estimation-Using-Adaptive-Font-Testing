# Phase E Figure Generation Report

Generated: 2026-11-29T01:45:54

## Source verification

- inv_958: True
- reg_941: True
- cls_933: True
- oof_2900: True
- oof_per_model_290: True
- folds_291: True
- pid320_od_unresolved: True
- missing_targets_17: True
- missing_targets_not_supervised_either: 17

## Outputs

- Figures generated: 18
- Figures omitted: 0
- Tables generated: 12
- Output root: `experiments/full_dataset_clean_restart_v2/figures`

## Generated figures

- Figure 1: Raw-to-model data flow and eligibility — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure1_dataset_utilization.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure1_dataset_utilization.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure1_dataset_utilization.svg
- Figure 2: Original raw file composition by source folder — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure2_dataset_composition.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure2_dataset_composition.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure2_dataset_composition.svg
- Figure 3: Reference sphere distribution in regression-eligible population — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure3_sphere_distribution.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure3_sphere_distribution.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure3_sphere_distribution.svg
- Figure 4: UV1 verified architecture — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure4_UV1_architecture.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure4_UV1_architecture.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure4_UV1_architecture.svg
- Figure 5: UV2 verified architecture with fellow-eye integration — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure5_UV2_architecture.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure5_UV2_architecture.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure5_UV2_architecture.svg
- Figure 6: Validation workflow and leakage controls — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure6_validation_workflow.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure6_validation_workflow.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure6_validation_workflow.svg
- Figure 7: Actual vs predicted sphere for regression models — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure7_actual_vs_predicted.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure7_actual_vs_predicted.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure7_actual_vs_predicted.svg
- Figure 8: Residual distributions for regression models — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure8_residual_distribution.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure8_residual_distribution.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure8_residual_distribution.svg
- Figure 9: Regression performance comparison across models — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure9_regression_performance.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure9_regression_performance.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure9_regression_performance.svg
- Figure 10: Within-diopter accuracy for regression models — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure10_within_diopter_accuracy.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure10_within_diopter_accuracy.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure10_within_diopter_accuracy.svg
- Figure 11: Classification confusion matrices — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure11_confusion_matrices.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure11_confusion_matrices.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure11_confusion_matrices.svg
- Figure 12: ROC curves for classification models — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure12_roc_curves.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure12_roc_curves.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure12_roc_curves.svg
- Figure 13: Precision-recall curves for classification models — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure13_pr_curves.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure13_pr_curves.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure13_pr_curves.svg
- Figure 14: Calibration plots for classification models — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure14_calibration_plots.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure14_calibration_plots.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure14_calibration_plots.svg
- Figure 15: RandomForestClassifier feature importance (top 20) — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure15_feature_importance.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure15_feature_importance.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure15_feature_importance.svg
- Figure 16: Prediction error analysis — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure16_prediction_error_analysis.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure16_prediction_error_analysis.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure16_prediction_error_analysis.svg
- Figure 17: PRIMARY vs expanded clean-restart model comparison — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure17_primary_vs_expanded.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure17_primary_vs_expanded.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure17_primary_vs_expanded.svg
- Figure 18: OD vs OS reference and predictions — experiments/full_dataset_clean_restart_v2/figures/PNG/Figure18_od_vs_os.png | experiments/full_dataset_clean_restart_v2/figures/PDF/Figure18_od_vs_os.pdf | experiments/full_dataset_clean_restart_v2/figures/SVG/Figure18_od_vs_os.svg

## Omitted figures


## Disclosures

- Canonical OOF coverage 290/291 per model-task; PID 320 OD unresolved (raw "nomal"), excluded; no fabricated prediction/reference sphere.
- 5-fold PRIMARY-anchored common-test CV (n=5). Small/inconsistent differences not interpreted as superiority.
- No external clinical validation.
- 958 raw files are not 958 independent participants.
- No model retraining, no prediction modification, no HTML v3 modification, no model promotion.
