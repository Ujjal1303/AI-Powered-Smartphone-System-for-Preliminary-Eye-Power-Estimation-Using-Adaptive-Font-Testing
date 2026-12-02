# Figure Audit (6 Existing Figures)

**Preservation:** No original figures modified/deleted. Audit is read-only.

## Audited files
| Requested | Found | Path | Size | Date |
|---|---|---|---:|---|
| calibration_curves.png | Yes | `figures/calibration_curves.png` | 259784 | 11/21/2026 02:27:39 |
| age_stratified_mae(2).png | Name variant found | `figures/age_stratified_mae.png` | 93388 | 11/20/2026 13:43:46 |
| feature_correlation_heatmap.png | Yes | `figures/feature_correlation_heatmap.png` | 434908 | 11/21/2026 02:27:36 |
| nn_loss_curve(2).png | Name variant found | `figures/nn_loss_curve.png` | 162221 | 11/20/2026 13:43:46 |
| nn_training_history.png | Yes | `figures/nn_training_history.png` | 185117 | 11/21/2026 02:27:35 |
| pred_vs_actual_linear_regression.png | Yes | `figures/pred_vs_actual_linear_regression.png` | 117033 | 11/21/2026 02:27:27 |

## 1. Calibration curves (`figures/calibration_curves.png`)
- **Verified recalculation (PRIMARY CV OOF, 291 rows, -0.25 label):** Brier/ECE10-uniform = Baseline majority 0.275/0.275, Logistic 0.040/0.041, RF 0.040/0.034, XGB 0.043/0.036, MLP 0.058/0.059, HybridUV2 0.048/0.081 (from `primary_per_participant_predictions.csv`).
- **Audit finding:** Existing figure may be from older pipeline/data; exact binning, CI, and sample counts not embedded. HybridUV2 calibration should be shown with bin counts and CI; ECE depends on binning scheme. UV1/UV2 calibration comparability requires same split, label definition, and probability source.
- **Recommendation:** Regenerate from verified OOF predictions with bin counts, Wilson/Bootstrap CI, Brier, ECE, and label-definition note.

## 2. Age-stratified MAE (`figures/age_stratified_mae.png`)
- **Data reality:** PRIMARY ages present: 18-26,28,29 only (n rows 291). Age bins in CV OOF: <=20 n=64/33p, 21-25 n=217/111p, 26-30 n=10/5p, 31+ n=0.
- **Audit finding:** Figure showing only one age group is plausible if old cohort/split had narrow age range, but it is **not representative** of current PRIMARY unless explicitly scoped. No 31+ data exists; cannot invent missing age categories.
- **Recommendation:** Report available bins with sample counts; suppress empty bins; label as limited age range.

## 3. Feature correlation heatmap (`figures/feature_correlation_heatmap.png`)
- **Verified (PRIMARY eye_level_dataset.csv, n=291):** near_min_font vs near_accuracy r=-0.937; far_min_font vs far_accuracy r=-0.941; near_accuracy vs far_accuracy r=0.930; near_min_font vs far_min_font r=0.891. Age vs cs_factor/A_max are deterministic formulas by design in pipeline (A_max=max(0,25-0.4*age), cs_factor=max(0.60,1-0.006*max(0,age-20))) - expected perfect/near-perfect functional dependence, not leakage.
- **Audit finding:** High near/far and font/accuracy correlations indicate redundancy/multicollinearity; acceptable for tree models but problematic for linear coefficient interpretation. No target leakage found in those pairs.

## 4. Neural network training curves (`figures/nn_loss_curve.png`, `nn_training_history.png`)
- **History file:** `results/nn_training_history.csv` (118 epochs). Last epochs show train loss decreasing (0.171) while val_loss ~0.335 higher than best val region (~0.327 around epoch 114-116), indicating mild overfitting/validation plateau.
- **Audit finding:** Need to confirm which NN run/dataset produced figure (old split). Curves should report best val epoch, early stopping, regularization, and dataset/split.

## 5. Linear regression pred vs actual (`figures/pred_vs_actual_linear_regression.png`)
- **Verified CV pooled OOF:** MAE 0.689, RMSE 1.026, R2 0.761; fold-mean R2 0.736?0.114 (matches reported 0.736). Holdout R2 0.775.
- **Discrepancy explanation:** 0.585 likely from older/different split or pooled-vs-fold/reporting difference; current PRIMARY v3 table reports fold-mean R2 0.736. No recalculation supports 0.585 on current primary predictions.
- **Residual behavior:** predictions range [-6.92, 0.072], 5 predictions >0 (impossible for this sphere scale), none < -8; model underestimates high myopia and can produce non-physical positive sphere predictions - expected linear-model limitation.

## 6. Overall figure quality gate
- Existing figures are historical artifacts; preserve them. Before publication use, regenerate from verified current PRIMARY/SENS/MAX_VALID_INDEPENDENT outputs with 300 DPI PNG+PDF, sample sizes, CIs/error bars where applicable, cutoff/label definitions, and split protocol labels.
