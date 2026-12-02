# Chapter 5 — Results and Discussion

## 5.1 Experimental Setup
Results are from the Phase D clean full-dataset restart, evaluated with PRIMARY-anchored 5-fold common-test validation. Canonical OOF coverage is 290/291 per model-task (2900 rows total). PID 320 OD is unresolved and excluded. No retraining or prediction modification was performed in Phases E/F/G.

## 5.2 Regression Results (Fold Mean +/- SD)
| Model | MAE (D) | RMSE (D) | R2 |
|---|---:|---:|---:|
| UV1 | 0.8454 +/- 0.0707 | 1.3372 +/- 0.1627 | 0.5436 +/- 0.2518 |
| UV2 | 0.8488 +/- 0.1355 | 1.5192 +/- 0.4353 | 0.3183 +/- 0.5833 |
| Ridge | 0.9633 +/- 0.1661 | 1.4270 +/- 0.2692 | 0.5134 +/- 0.1706 |
| Random Forest Regressor | 0.9930 +/- 0.2234 | 1.7840 +/- 0.7636 | 0.1748 +/- 0.6968 |
| XGBoost Regressor | 1.1048 +/- 0.2521 | 2.4588 +/- 1.4725 | -1.6599 +/- 3.8938 |

UV1 and UV2 have similar MAE means; differences are small relative to fold variability (n=5). This does not establish robust superiority.

## 5.3 Classification Results (Fold Mean +/- SD)
| Model | Accuracy | F1 | ROC-AUC | Brier |
|---|---:|---:|---:|---:|
| Random Forest Classifier | 90.70% | 0.9272 | 0.9600 | 0.0712 |
| XGBoost Classifier | 90.70% | 0.9271 | 0.9543 | 0.0785 |
| Logistic Regression | 86.92% | 0.8899 | 0.9579 | 0.0968 |
| UV1 | 79.70% | 0.8143 | 0.9161 | 0.1392 |
| UV2 | 78.34% | 0.8008 | 0.9321 | 0.1382 |

Random Forest and XGBoost show the strongest classification performance in this internal evaluation. UV1/UV2 classification performance is lower than tree baselines in this clean-restart run.

## 5.4 Comparison with PRIMARY
Primary-vs-expanded comparisons use identical common-test observations. Observed differences are mixed and small; they do not demonstrate robust superiority of expanded models over PRIMARY. No model promotion is warranted.

## 5.5 Independent Audit Summary
Phase F reported PASS WITH LIMITATIONS. Frozen checkpoints verified; audited metric recalculations matched; no confirmed participant-fold leakage in static checks. Limitations remain: human visual proofing of figures pending, no external clinical validation, 5-fold variability, 290/291 coverage, PID 320 unresolved, and residual preprocessing/fellow-eye process risk.

## 5.6 Discussion
The results support feasibility of browser-based spherical power screening research under controlled internal validation. They do not support clinical diagnosis, disease detection, cylinder/astigmatism estimation, or external clinical deployment claims. Reporting must preserve all mandatory disclosures.
