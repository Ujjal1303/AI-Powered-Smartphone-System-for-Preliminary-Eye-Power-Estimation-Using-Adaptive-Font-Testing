# Phase 3 Full Run 1 — Final Training Report

## Status: COMPLETED

- Run: `results/phase3_full_run1/` (versioned; V1-V4 untouched)
- Protocol: frozen Phase 2/2.1 nested participant-level CV, 5 outer folds × 5 inner folds, seed 42, cutoff -0.50 D
- Dataset: MAX_VALID_INDEPENDENT, 149 participants / 291 eyes (190 myopia, 101 normal @ -0.50D)
- Tasks: regression (sphere) + classification (label_m050)
- Predictions: 4074 rows (291 eyes × 7 reg models + 291 eyes × 7 cls models), no duplicates, no fold mismatch, no participant overlap
- Artifacts: 70/70 exist, 70/70 fresh-process reload OK, 70/70 prediction-equivalent <=1e-8

## Regression (outer-test pooled/fold mean±SD)
| Model | MAE | RMSE | R² | MedianAE | within±0.25D | within±0.50D |
|---|---:|---:|---:|---:|---:|---:|
| UV2 | 0.6348±0.0500 | 0.9789±0.1069 | 0.7583±0.0927 | 0.3726±0.1349 | 0.4060±0.0865 | 0.5776±0.0618 |
| Random_Forest | 0.6497±0.0303 | 0.9936±0.0397 | 0.7563±0.0736 | 0.3987±0.1030 | 0.3855±0.0725 | 0.5604±0.0722 |
| UV1 | 0.6630±0.0562 | 1.0064±0.1127 | 0.7428±0.1072 | 0.3711±0.1389 | 0.4155±0.0763 | 0.5602±0.0982 |
| MLP | 0.6975±0.0852 | 1.0456±0.1284 | 0.7124±0.1534 | 0.4096±0.1065 | 0.3749±0.0863 | 0.5572±0.0800 |
| Linear_Regression | 0.7050±0.0731 | 1.0099±0.1274 | 0.7388±0.1108 | 0.4416±0.0870 | 0.2883±0.0547 | 0.5497±0.0595 |
| XGBoost | 0.7648±0.1326 | 1.2003±0.1896 | 0.6522±0.0958 | 0.4090±0.1763 | 0.4162±0.0361 | 0.5505±0.0904 |
| Baseline_mean | 1.6983±0.1757 | 2.0927±0.2885 | -0.0327±0.0435 | 1.7238±0.1336 | 0.0757±0.0449 | 0.1514±0.0449 |

## Classification (outer-test fold mean±SD)
| Model | Accuracy | Precision | Recall | Sensitivity | Specificity | F1 | ROC-AUC | PR-AUC | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Random_Forest | 0.9177±0.0328 | 0.9253±0.0360 | 0.9539±0.0464 | 0.9539±0.0464 | 0.8495±0.0854 | 0.9384±0.0226 | 0.9711±0.0104 | 0.9833±0.0051 | 0.0613±0.0183 |
| UV1 | 0.9176±0.0306 | 0.9540±0.0526 | 0.9207±0.0327 | 0.9207±0.0327 | 0.9094±0.1165 | 0.9359±0.0228 | 0.9783±0.0116 | 0.9885±0.0055 | 0.0653±0.0155 |
| UV2 | 0.9175±0.0332 | 0.9521±0.0632 | 0.9256±0.0299 | 0.9256±0.0299 | 0.8956±0.1629 | 0.9369±0.0205 | 0.9820±0.0106 | 0.9903±0.0058 | 0.0582±0.0148 |
| XGBoost | 0.9074±0.0375 | 0.9246±0.0443 | 0.9378±0.0381 | 0.9378±0.0381 | 0.8489±0.1100 | 0.9302±0.0258 | 0.9744±0.0046 | 0.9866±0.0014 | 0.0743±0.0251 |
| Logistic_Regression | 0.8834±0.0401 | 0.9402±0.0564 | 0.8779±0.0437 | 0.8779±0.0437 | 0.8911±0.1125 | 0.9069±0.0356 | 0.9731±0.0161 | 0.9860±0.0079 | 0.0732±0.0207 |
| MLP | 0.8767±0.0607 | 0.9257±0.0615 | 0.8837±0.0572 | 0.8837±0.0572 | 0.8584±0.1285 | 0.9032±0.0477 | 0.9612±0.0213 | 0.9797±0.0117 | 0.0868±0.0295 |
| Baseline_majority | 0.6530±0.0373 | 0.6530±0.0373 | 1.0000±0.0000 | 1.0000±0.0000 | 0.0000±0.0000 | 0.7896±0.0278 | 0.5000±0.0000 | 0.6530±0.0373 | 0.3470±0.0373 |

## UV1 vs UV2 (paired participant-level, outer-test OOF)
- Reg MAE diff UV1-UV2: 0.0166 (95% CI -0.0357,0.0671), Wilcoxon p=0.1264
- Cls Accuracy diff UV1-UV2: 0.0000 (95% CI -0.0303,0.0336), Wilcoxon p=0.9759

## Integrity
- No outer-test tuning/selection; UV2 selected by inner CV only.
- No original data/model/architecture/cutoff changes.
- Old overlapping holdout is not independent external validation.
- Cross-validation performance is not clinical validation.

## Deliverables
- Reports: final_training_report.md, model_comparison_report.md, validation_and_leakage_report.md, figure_index.md
- Tables: final_regression_comparison.xlsx, final_classification_comparison.xlsx, statistical_comparison.xlsx, participant_error_analysis.xlsx
- Manifest: manifests/final_execution_manifest.json