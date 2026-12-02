# Classification Metric Audit

## Verdict: **PASS WITH MINOR ISSUES**

## Recalculation
Independent recalculation matches Phase 3 summary metrics (105/105 comparisons match). Positive class = Myopia (sphere <= -0.50D, label 1). Confusion matrix orientation: rows [true normal, true myopia], cols [pred normal, pred myopia], i.e. [[TN,FP],[FN,TP]].

## Key results (fold mean ± SD)
| Model | Acc | F1 | ROC-AUC | PR-AUC | Brier | Sens | Spec |
|---|---:|---:|---:|---:|---:|---:|---:|
| Random_Forest | 0.9177±0.0328 | 0.9384±0.0226 | 0.9711±0.0104 | 0.9833±0.0051 | 0.0613±0.0183 | 0.9539±0.0464 | 0.8495±0.0854 |
| UV2 | 0.9175±0.0332 | 0.9369±0.0205 | 0.9820±0.0106 | 0.9903±0.0058 | 0.0582±0.0148 | 0.9256±0.0299 | 0.8956±0.1629 |
| UV1 | 0.9176±0.0306 | 0.9359±0.0228 | 0.9783±0.0116 | 0.9885±0.0055 | 0.0653±0.0155 | 0.9207±0.0327 | 0.9094±0.1165 |
| XGBoost | 0.9074±0.0375 | 0.9302±0.0258 | 0.9744±0.0046 | 0.9866±0.0014 | 0.0743±0.0251 | 0.9378±0.0381 | 0.8489±0.1100 |
| Logistic_Regression | 0.8834±0.0401 | 0.9069±0.0356 | 0.9731±0.0161 | 0.9860±0.0079 | 0.0732±0.0207 | 0.8779±0.0437 | 0.8911±0.1125 |
| MLP | 0.8767±0.0607 | 0.9032±0.0477 | 0.9612±0.0213 | 0.9797±0.0117 | 0.0868±0.0295 | 0.8837±0.0572 | 0.8584±0.1285 |
| Baseline_majority | 0.6530±0.0373 | 0.7896±0.0278 | 0.5000±0.0000 | 0.6530±0.0373 | 0.3470±0.0373 | 1.0000±0.0000 | 0.0000±0.0000 |

## Baseline_majority audit
- n=291, y_true counts {'1.0': 190, '0.0': 101}, y_pred counts {'1.0': 291}, prob_unique=[1.0]
- CM [[TN,FP],[FN,TP]] = [[0, 101], [0, 190]]
- Sensitivity/Recall = TP/(TP+FN)=190/190=1.0; Specificity=TN/(TN+FP)=0/101=0.0. This is mathematically consistent with constant positive prediction.
- ROC-AUC=0.5 is consistent with constant probability. PR-AUC≈0.6529 equals positive prevalence for a constant-score classifier (sklearn average_precision_score behavior) — mathematically consistent but can be misinterpreted; reports should note baseline prevalence context.

## Minor issues
- Baseline PR-AUC/sensitivity can look deceptively strong without prevalence/context. Recommend explicit prevalence note in tables/figures.
- Some per-participant classification bootstrap CIs are narrow/degenerate for small eye counts; interpret cautiously.
