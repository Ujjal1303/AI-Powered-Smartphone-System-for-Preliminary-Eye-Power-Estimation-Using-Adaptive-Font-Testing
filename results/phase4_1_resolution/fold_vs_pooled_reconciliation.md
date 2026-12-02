# Fold-mean vs Pooled OOF Reconciliation

## Rule
- **Model comparison primary metric**: fold mean ± SD across 5 outer folds (respects fold structure).
- **Pooled OOF**: computed over all 291 outer-test eyes pooled; reported separately as supplementary. May differ from fold mean, especially R².

## Regression (MAE, R²)
| Model | MAE fold mean±SD | MAE pooled OOF | R² fold mean±SD | R² pooled OOF |
|---|---:|---:|---:|---:|
| UV2 | 0.6348±0.0500 | 0.6347 | 0.7583±0.0927 | 0.7800 |
| Random_Forest | 0.6497±0.0303 | 0.6497 | 0.7563±0.0736 | 0.7752 |
| UV1 | 0.6630±0.0562 | 0.6627 | 0.7428±0.1072 | 0.7674 |
| MLP | 0.6975±0.0852 | 0.6979 | 0.7124±0.1534 | 0.7481 |
| Linear_Regression | 0.7050±0.0731 | 0.7046 | 0.7388±0.1108 | 0.7650 |
| XGBoost | 0.7648±0.1326 | 0.7653 | 0.6522±0.0958 | 0.6655 |
| Baseline_mean | 1.6983±0.1757 | 1.6968 | -0.0327±0.0435 | -0.0091 |

## Classification (F1, ROC-AUC, Brier)
| Model | F1 fold mean±SD | F1 pooled OOF | ROC-AUC fold mean±SD | ROC-AUC pooled OOF | Brier fold mean±SD | Brier pooled OOF |
|---|---:|---:|---:|---:|---:|---:|
| Random_Forest | 0.9384±0.0226 | 0.9378 | 0.9711±0.0104 | 0.9715 | 0.0613±0.0183 | 0.0614 |
| UV2 | 0.9369±0.0205 | 0.9362 | 0.9820±0.0106 | 0.9782 | 0.0582±0.0148 | 0.0582 |
| UV1 | 0.9359±0.0228 | 0.9358 | 0.9783±0.0116 | 0.9748 | 0.0653±0.0155 | 0.0654 |
| XGBoost | 0.9302±0.0258 | 0.9295 | 0.9744±0.0046 | 0.9740 | 0.0743±0.0251 | 0.0745 |
| Logistic_Regression | 0.9069±0.0356 | 0.9076 | 0.9731±0.0161 | 0.9723 | 0.0732±0.0207 | 0.0733 |
| MLP | 0.9032±0.0477 | 0.9032 | 0.9612±0.0213 | 0.9623 | 0.0868±0.0295 | 0.0870 |
| Baseline_majority | 0.7896±0.0278 | 0.7900 | 0.5000±0.0000 | 0.5000 | 0.3470±0.0373 | 0.3471 |