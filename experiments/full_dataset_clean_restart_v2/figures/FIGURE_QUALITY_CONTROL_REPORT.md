# Phase E Figure Quality Control Report

Generated: 2026-11-29T01:45:54

## Source verification checks

- inv_958: True
- reg_941: True
- cls_933: True
- oof_2900: True
- oof_per_model_290: True
- folds_291: True
- pid320_od_unresolved: True
- missing_targets_17: True

## Figure QC

| Figure | Title | Status | Notes |
|---:|---|---|---|
| 1 | Raw-to-model data flow and eligibility | PASS | Counts match frozen manifests; readable. |
| 2 | Original raw file composition by source folder | PASS | Clear labels. |
| 3 | Reference sphere distribution in regression-eligible population | PASS | Cutoff and groups visible. |
| 4 | UV1 verified architecture | PASS | Architecture reflects UVModel experts/meta structure. |
| 5 | UV2 verified architecture with fellow-eye integration | PASS | Reflects HybridUV2 fellow/delta/meta structure. |
| 6 | Validation workflow and leakage controls | PASS | Workflow matches frozen Phase C/D design. |
| 7 | Actual vs predicted sphere for regression models | PASS | Pooled OOF shown; n=290 labeled. |
| 8 | Residual distributions for regression models | PASS | Residuals computed as y_pred-y_true. |
| 9 | Regression performance comparison across models | PASS | Error bars = fold SD (n=5). |
| 10 | Within-diopter accuracy for regression models | PASS | Thresholds labeled with units. |
| 11 | Classification confusion matrices | PASS | Confusion matrices use canonical OOF y_true/y_pred. |
| 12 | ROC curves for classification models | PASS | AUC from pooled canonical OOF probabilities. |
| 13 | Precision-recall curves for classification models | PASS | AP from pooled canonical OOF probabilities. |
| 14 | Calibration plots for classification models | PASS | Quantile bins used; small-n limitation disclosed. |
| 15 | RandomForestClassifier feature importance (top 20) | PASS | Aggregated across fold RF models with SD; limited to verifiable model. |
| 16 | Prediction error analysis | PASS | Multiple error views; no causal claims. |
| 17 | PRIMARY vs expanded clean-restart model comparison | PASS | Identical common-test comparison clearly labeled. |
| 18 | OD vs OS reference and predictions | PASS | Paired records only; no forced pairing. |
