# Regression Metric Audit

## Verdict: **PASS**

## Recalculation
Independent recalculation from `results/phase3_full_run1/predictions/outer_test_predictions_all.csv` matches Phase 3 fold mean±SD for all models/metrics (105/105 metric comparisons match within 1e-6; see `table_audit/metric_reconciliation.csv`).

## Key results (fold mean ± SD | pooled OOF)
| Model | MAE fold | RMSE fold | R² fold | R² pooled | MedAE fold | ±0.25D | ±0.50D |
|---|---:|---:|---:|---:|---:|---:|---:|
| UV2 | 0.6348±0.0500 | 0.9789±0.1069 | 0.7583±0.0927 | 0.7800 | 0.3726±0.1349 | 0.4060±0.0865 | 0.5776±0.0618 |
| Random_Forest | 0.6497±0.0303 | 0.9936±0.0397 | 0.7563±0.0736 | 0.7752 | 0.3987±0.1030 | 0.3855±0.0725 | 0.5604±0.0722 |
| UV1 | 0.6630±0.0562 | 1.0064±0.1127 | 0.7428±0.1072 | 0.7674 | 0.3711±0.1389 | 0.4155±0.0763 | 0.5602±0.0982 |
| MLP | 0.6975±0.0852 | 1.0456±0.1284 | 0.7124±0.1534 | 0.7481 | 0.4096±0.1065 | 0.3749±0.0863 | 0.5572±0.0800 |
| Linear_Regression | 0.7050±0.0731 | 1.0099±0.1274 | 0.7388±0.1108 | 0.7650 | 0.4416±0.0870 | 0.2883±0.0547 | 0.5497±0.0595 |
| XGBoost | 0.7648±0.1326 | 1.2003±0.1896 | 0.6522±0.0958 | 0.6655 | 0.4090±0.1763 | 0.4162±0.0361 | 0.5505±0.0904 |
| Baseline_mean | 1.6983±0.1757 | 2.0927±0.2885 | -0.0327±0.0435 | -0.0091 | 1.7238±0.1336 | 0.0757±0.0449 | 0.1514±0.0449 |

## Notes
- Fold-wise mean R² and pooled OOF R² differ by definition; both reported.
- Verified best observed regression model by mean fold MAE: **UV2** (MAE 0.6348±0.0500 D). Not a clinical-accuracy claim.
