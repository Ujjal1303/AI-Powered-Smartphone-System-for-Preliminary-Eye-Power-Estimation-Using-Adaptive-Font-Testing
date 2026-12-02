# Full Dataset V1 Degradation Analysis

- Generated: 2026-11-29T00:03:30
- Read-only investigation. No retraining, no dataset modification, no HTML v3/PRIMARY/Phase 3 changes.

## 1. Identical-feature target conflicts

- Measurement-hash groups: **354**. Sphere-conflict groups: **32**. Class-conflict groups (@ -0.50D): **25**.
- Conflict-group records: sphere 239, class 215.
- Cross-ID identical groups (n_participant_ids>1): **69**; all marked `UNKNOWN_NO_PROVENANCE_BEYOND_ID_FILENAME_FOLDER` (no independent-source proof in files alone).
- These groups create impossible/contradictory supervised targets for identical inputs, directly increasing irreducible error and harming calibration.

| Group | records | PIDs | OD/OS | sphere values | diagnoses | class conflict | reg MAE | cls err |
|---|---:|---:|---:|---|---|---:|---:|---:|
| MG_240 | 23 | 22 | 16/7 | -2.250;-1.750;-1.000;-0.750;-0.250;0.000 | myopia;normal | True | 0.613 | 0.391 |
| MG_222 | 18 | 18 | 8/10 | -2.000;-1.000;-0.500;-0.250;0.000 | myopia;normal | True | 0.800 | 0.593 |
| MG_15 | 14 | 7 | 7/7 | -4.000;-3.500;-2.750;-1.500;-0.250;0.000 | myopia;normal | True | 1.655 | 0.429 |
| MG_178 | 9 | 9 | 0/9 | -7.000;-3.500;-3.250;-0.500;0.000 | myopia;normal | True | 1.800 | 0.222 |
| MG_214 | 9 | 9 | 9/0 | -7.500;-4.500;-3.500;-1.500;-0.250;0.000 | myopia;normal | True | 1.899 | 0.333 |
| MG_290 | 9 | 9 | 0/9 | -7.000;-4.000;-3.500;-1.500;-0.250;0.000 | myopia;normal | True | 2.188 | 0.333 |
| MG_319 | 9 | 9 | 9/0 | -7.500;-4.000;-3.000;-0.750;0.000 | myopia;normal | True | 1.954 | 0.222 |
| MG_275 | 8 | 8 | 8/0 | -6.000;-4.000;-2.250;-0.250;0.000 | myopia;normal | True | 2.258 | 0.500 |
| MG_70 | 8 | 8 | 0/8 | -6.000;-3.500;-2.000;-0.500;-0.250;0.000 | myopia;normal | True | 1.973 | 0.375 |
| MG_137 | 7 | 7 | 0/7 | -3.500;-2.750;-2.000;-1.500;0.000 | myopia;normal | True | 2.466 | 0.286 |
| MG_183 | 7 | 7 | 0/7 | -3.500;-1.500;-1.000;-0.500;0.000 | myopia;normal | True | 4.149 | 0.286 |
| MG_198 | 7 | 7 | 0/7 | -7.000;-2.750;-2.500;-1.000;-0.500;0.000 | myopia;normal | True | 2.218 | 0.286 |
| MG_201 | 7 | 7 | 0/7 | -3.500;-3.250;-2.500;-2.250;-2.000;0.000 | myopia;normal | True | 1.452 | 0.286 |
| MG_212 | 7 | 7 | 0/7 | -5.000;-3.500;-0.500;0.000 | myopia;normal | True | 1.987 | 0.286 |
| MG_232 | 7 | 7 | 0/7 | -6.000;-3.500;-1.750;-1.500;-1.000;0.000 | myopia;normal | True | 3.202 | 0.143 |

## 2. Regression degradation evidence

- **CatBoostRegressor**: MAE 1.0692, RMSE 2.9258, R2 0.1488, median AE 0.4889, p95 AE 3.5047, max AE 75.6240. Top20 abs-error mean 9.5797; top20 share of squared error 80.14%. Conflict rows 237, conflict MAE 1.7261 vs non-conflict MAE 0.8481.
- **ExtraTreesRegressor**: MAE 1.1288, RMSE 3.2965, R2 -0.0806, median AE 0.4688, p95 AE 3.7842, max AE 75.5206. Top20 abs-error mean 13.7721; top20 share of squared error 83.94%. Conflict rows 237, conflict MAE 1.7566 vs non-conflict MAE 0.9174.
- **RandomForestRegressor**: MAE 1.0779, RMSE 3.0220, R2 0.0919, median AE 0.4731, p95 AE 3.6931, max AE 75.5566. Top20 abs-error mean 10.7490; top20 share of squared error 80.50%. Conflict rows 237, conflict MAE 1.9345 vs non-conflict MAE 0.7895.
- **Ridge**: MAE 1.2808, RMSE 3.0738, R2 0.0605, median AE 0.5170, p95 AE 4.4077, max AE 75.5887. Top20 abs-error mean 9.8604; top20 share of squared error 73.11%. Conflict rows 237, conflict MAE 2.0568 vs non-conflict MAE 1.0195.
- **XGBRegressor**: MAE 1.1497, RMSE 3.1296, R2 0.0261, median AE 0.5977, p95 AE 3.6545, max AE 75.4630. Top20 abs-error mean 11.5278; top20 share of squared error 80.64%. Conflict rows 237, conflict MAE 1.7161 vs non-conflict MAE 0.9590.

- High RMSE is driven by a heavy-tailed error distribution: large max/p95 errors and large top20 squared-error share. Conflict groups have materially higher MAE than non-conflict rows in most models.
- Worst sphere bins and highest-error participants/eyes/groups are saved as `regression_by_sphere_bin_*.csv`, `regression_by_participant_*.csv`, `regression_by_eye_*.csv`, `regression_top_measurement_groups_*.csv`, `regression_top_errors_*.csv`.

## 3. Classification degradation evidence

- **LogisticRegression**: Acc 0.8650, Sens 0.9129, Spec 0.8206, Prec 0.8246, F1 0.8665, ROC-AUC 0.8906, PR-AUC 0.8150, Brier 0.1192. FP=87, FN=39, FP mean prob 0.865, FN mean prob 0.247. Conflict rows 215, conflict error rate 0.279.
- **RandomForestClassifier**: Acc 0.7996, Sens 0.9464, Spec 0.6639, Prec 0.7223, F1 0.8193, ROC-AUC 0.8893, PR-AUC 0.8234, Brier 0.1354. FP=163, FN=24, FP mean prob 0.743, FN mean prob 0.254. Conflict rows 215, conflict error rate 0.395.
- **XGBClassifier**: Acc 0.8307, Sens 0.9129, Spec 0.7546, Prec 0.7746, F1 0.8381, ROC-AUC 0.8875, PR-AUC 0.8270, Brier 0.1434. FP=119, FN=39, FP mean prob 0.884, FN mean prob 0.272. Conflict rows 215, conflict error rate 0.326.

- Errors concentrate in conflicting/ambiguous identical-measurement groups and borderline spheres near -0.50D. Calibration is worse than PRIMARY (higher Brier), consistent with noisy/contradictory labels.
- Per-model FP/FN details saved as `classification_errors_*.csv`.

## 4. Validation fairness / comparability

- Full V1 regression CV: 941 records, 5 folds, 183 leakage groups, 429 PIDs, 349 measurement groups. Fold sizes: {'0': 374, '1': 142, '2': 142, '3': 142, '4': 141}. Largest leakage group: 374 records / 149 PIDs.
- PRIMARY Phase 3 used participant-grouped nested CV on a cleaned 149-participant/291-eye cohort. Full V1 used union-group GroupKFold on expanded/conflicted data.
- **Not directly comparable as a clean model-quality A/B.** Full V1 is a harder/noisier cohort with connected leakage groups and target conflicts; degradation reflects data quality + evaluation design differences, not only algorithm weakness. The comparison is useful as a coverage/stress experiment, not as a fair replacement decision.

## 5. Cause attribution (evidence-based)

| Hypothesis | Evidence | Assessment |
|---|---|---|
| Target conflicts / duplicate measurement patterns | 32 sphere-conflict groups, 25 class-conflict groups; conflict rows have higher MAE/error rates | **Primary contributor** |
| Expanded data quality / provenance ambiguity | 69 cross-ID identical-measurement groups; no independent-source proof; missing/unparseable labels retained in inventory | **Primary contributor** |
| Validation split differences | PRIMARY participant-grouped nested CV vs Full V1 union-group KFold with large connected groups | **Major comparability confounder** |
| Weighting strategy | Inverse-group/same-ID weighting reduces duplication but cannot resolve contradictory labels | **Secondary/mitigation only** |
| Algorithm family | Same/similar families underperform vs PRIMARY on same task; no evidence of algorithmic gain | **Not primary cause** |
| Distribution shift | Expanded cohort includes conflicting/extreme/ambiguous cases absent from PRIMARY | **Contributor** |

## 6. Recommended next controlled experiment

See `controlled_experiment_recommendation.md`. Run A–D with identical models/preprocessing/seeds/metrics: A PRIMARY baseline, B expanded eligible, C expanded minus target-conflict groups, D weighting ablation. Do not promote to HTML v3 without conflict audit and comparable evaluation.

## 7. Deliverables
- `experiments/full_dataset_v1/diagnostics/FULL_DATASET_DEGRADATION_ANALYSIS.md`
- `experiments/full_dataset_v1/diagnostics/identical_feature_target_conflict_report.csv`
- `experiments/full_dataset_v1/diagnostics/regression_error_analysis.csv`
- `experiments/full_dataset_v1/diagnostics/classification_error_analysis.csv`
- `experiments/full_dataset_v1/diagnostics/controlled_experiment_recommendation.md`
