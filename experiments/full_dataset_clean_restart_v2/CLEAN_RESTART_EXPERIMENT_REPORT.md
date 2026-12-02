# Clean Restart V2 Experiment Report

- Generated: 2026-11-29T01:08:33
- Phase D clean full-dataset training on frozen protocol. No figures generated. No HTML v3 changes.
- Primary arm: B_EXPANDED_PRIMARY (all eligible records not touching test leakage groups), PRIMARY-anchored common test, 5 original Phase 3 folds preserved.
- No unauthorized undersampling: XGBoost subsample=1.0, RF bootstrap=False, no row deletion/sampling, manifest counts verified (958/941/933).

## Regression (fold mean ± SD)
| Model | MAE | RMSE | R2 | MedAE | <=0.25D | <=0.50D | <=1.00D |
|---|---:|---:|---:|---:|---:|---:|---:|
| UV1 | 0.8454±0.0707 | 1.3372±0.1627 | 0.5436±0.2518 | 0.4542 | 0.380 | 0.514 | 0.714 |
| UV2 | 0.8488±0.1355 | 1.5192±0.4353 | 0.3183±0.5833 | 0.5317 | 0.352 | 0.510 | 0.730 |
| Ridge | 0.9633±0.1661 | 1.4270±0.2692 | 0.5134±0.1706 | 0.6617 | 0.334 | 0.468 | 0.616 |
| RandomForestRegressor | 0.9930±0.2234 | 1.7840±0.7636 | 0.1748±0.6968 | 0.5387 | 0.387 | 0.501 | 0.690 |
| XGBRegressor | 1.1048±0.2521 | 2.4588±1.4725 | -1.6599±3.8938 | 0.6475 | 0.314 | 0.448 | 0.654 |

## Classification (fold mean ± SD, -0.50D, myopia positive)
| Model | Acc | Sens | Spec | Prec | F1 | ROC-AUC | PR-AUC | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RandomForestClassifier | 0.9070 | 0.9206 | 0.8842 | 0.9386 | 0.9272±0.0103 | 0.9600 | 0.9765 | 0.0712 |
| XGBClassifier | 0.9070 | 0.9206 | 0.8848 | 0.9365 | 0.9271±0.0114 | 0.9543 | 0.9710 | 0.0785 |
| LogisticRegression | 0.8692 | 0.8451 | 0.9143 | 0.9472 | 0.8899±0.0508 | 0.9579 | 0.9702 | 0.0968 |
| UV1 | 0.7970 | 0.7071 | 0.9605 | 0.9721 | 0.8143±0.0705 | 0.9161 | 0.9537 | 0.1392 |
| UV2 | 0.7834 | 0.6848 | 0.9605 | 0.9711 | 0.8008±0.0511 | 0.9321 | 0.9577 | 0.1382 |

## Integrity / selection
- All 958 source files inventoried; 941 reg / 933 cls eligible accounted for; 17 missing-target records retained in inventory, not fabricated.
- Leakage checks passed per fold; giant component (374) intact; 5 original folds preserved.
- No model promoted to HTML v3. PRIMARY remains authoritative until stronger, reproducible, leakage-safe improvement is demonstrated.
