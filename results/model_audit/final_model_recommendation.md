# Final Model Recommendation (Audit-Based)

**No retraining performed. No models/data overwritten.**

## 1. Verified current PRIMARY v3 CV (fold-mean, 5-fold StratifiedGroupKFold, participant-grouped)
Source: `results/tables/primary_metrics_cv_holdout.csv`, verified against `results/tables/primary_per_participant_predictions.csv`.

### Regression
| Model | MAE | RMSE | R2 | within_0.50 |
|---|---:|---:|---:|---:|
| HybridUV2 | 0.6077 | 1.0195* | 0.7635 | 60.93% |
| Random Forest | 0.6435 | 1.0277* | 0.7580 | 57.79% |
| MLP (Keras) | 0.6775 | 1.0756* | 0.7341 | 55.48% |
| Linear Regression | 0.6892 | 1.0704* | 0.7362 | 57.47% |
| XGBoost | 0.7338 | 1.2080* | 0.6655 | 54.74% |
| Baseline (mean) | 1.6946 | 2.1104* | -0.0165 | 15.18% |

\*RMSE from reported table/fold mean where available; verify before publication.

### Classification (-0.25D label definition)
| Model | Acc | F1 | ROC-AUC | Sens | Spec |
|---|---:|---:|---:|---:|---:|
| HybridUV2 | 0.9483 | 0.9645 | 0.9910 | 0.9764 | 0.8732 |
| Random Forest | 0.9487 | 0.9642 | 0.9880 | 0.9810 | 0.8608 |
| Logistic Regression | 0.9481 | 0.9625 | 0.9925 | 0.9429 | 0.9607 |
| XGBoost | 0.9419 | 0.9587 | 0.9705 | 0.9716 | 0.8592 |
| MLP (Keras) | 0.9242 | 0.9453 | 0.9726 | 0.9384 | 0.8858 |
| Baseline (majority) | 0.7255 | 0.8388 | 0.5000 | 1.0000 | 0.0000 |

## 2. Answers to required questions

1. **Best verified regression performance (current PRIMARY v3 CV):** HybridUV2 by MAE/R2/within_0.50 (MAE 0.608 D, R2 0.764). Advantage over RF is modest (?MAE ~0.036 D).
2. **Best verified classification performance:** Tie/near-tie. Logistic Regression has best ROC-AUC (0.9925) and specificity (0.961); HybridUV2/RF have top F1 (~0.9645). Choose by clinical operating point.
3. **Is UV2 genuinely better than UV1?** **Not established on identical current PRIMARY protocol.** UV1 historical artifact/cutoff (-0.50) and UV2/v3 evaluation (-0.25, different defaults) are not apples-to-apples. UV2 has stronger architectural rationale for fellow-eye correlation and better v3 CV MAE than non-hybrid baselines, but a fair UV1-vs-UV2 rerun under identical data/cutoff/features/split is required.
4. **Are existing reported results reliable?** **Partially.** Fold-mean metrics in `results/tables/primary_metrics_cv_holdout.csv` match recalculations. However, holdout is not independent (30/30 overlap with CV universe), and some older figures/files reflect historical pipelines.
5. **Possible validation limitations:** Non-independent holdout; small n (149 participants/291 eyes); class imbalance; limited age range (18-29); cutoff sensitivity (-0.25 vs -0.50 changes classification metrics materially); no external/site/temporal validation; duplicate-content exclusions reduce sample; fellow-eye dependence for UV2.
6. **Compatible artifacts with current PRIMARY dataset?** Preprocessor/sklearn/xgb/keras artifacts loadable; compatibility by feature schema must be confirmed before inference. `models/uv_model_v2.pkl` has 83 features including raw extra cols and ff extras (run_uv_v2 selected config), not identical to v3 default HybridUV2 feature set. `uv_model.pkl` is UV1 historical. None should be treated as validated for MAX_VALID_INDEPENDENT without rerun.
7. **Fix before retraining:** Freeze independent holdout; lock label definition/cutoff; use MAX_VALID_INDEPENDENT/A+C-cleaned dataset; enforce participant-group split; fit preprocessors inside fold only; log all seeds/configs; version artifacts; separate calibration/threshold selection from test.
8. **Recommended final training strategy:** Train on MAX_VALID_INDEPENDENT only; nested participant-level CV or external holdout; evaluate UV1, UV2, RF, XGB, LR, calibrated LR/RF under identical protocol; report fold-mean + CI/bootstrap; keep -0.25/-0.50 sensitivity analysis explicit.
9. **Independent validation still required:** New prospective participants (preferred), or temporal/site holdout. Current overlapping holdout is insufficient.
10. **Figures suitable for paper after regeneration:** Calibration, ROC/PR, confusion matrices, pred-vs-actual/Bland-Altman, MAE comparison with CI, age-stratified with n, correlation heatmap, SHAP (if methodologically sound), uncertainty/referral. Existing figures should be treated as historical unless regenerated from verified current data.

## 3. Recommendation
- **Primary candidate for next verified rerun:** HybridUV2 (regression) and Logistic Regression/HybridUV2/RF (classification), compared head-to-head under identical locked protocol.
- **Do not claim:** external validation, clinical validation, or UV2 superiority over UV1 until fair rerun + independent holdout.
