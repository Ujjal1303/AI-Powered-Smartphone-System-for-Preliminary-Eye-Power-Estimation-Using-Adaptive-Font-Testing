# Full 958-File Dataset Training Report

- Generated: 2026-11-28T23:55:27
- Scope: experimental, read-only to original research artifacts; no HTML v3 modification; no Phase 3/PRIMARY overwrite.
- Frozen myopia threshold preserved: `sphere <= -0.50 D`.

## 1. Data incorporation

- Total raw files inventoried/incorporated: **958** (myopia 566, normal 392).
- Unique parsed participant IDs retained: **430** (files with parsed PID: 945).
- All 958 raw files are present in `full_958_file_dataset.csv` with source filename/provenance, parsed ID/eye, SHA-256, measurement hash, labels, eligibility, leakage group, and weights.
- Identical 46-feature measurement vectors across different participant IDs were retained (no auto-quarantine). They were assigned measurement groups, conflict flags, and inverse-group weights.

## 2. Eligibility / use

- Supervised regression-eligible records: **941**
- Supervised classification-eligible records (in-scope myopia/normal, verified eye-specific label): **933**
- Out-of-scope classification but valid continuous sphere (separate regression-only): **8**
- Unsupervised/semi-supervised eligible records (usable measurement features): **958**
- Measurement groups: 354; groups with >1 PID: 69; sphere-conflict groups: 32; class-conflict groups: 25.
- Exact same-ID duplicate file variants: 4 (weighted 1/n within same PID+eye+measurement hash; traceable).

## 3. Missing/unusable for supervised ground truth

- Not supervised-regression-eligible: **17**
  - filename_unparsed;missing_label: 13
  - missing_label: 2
  - eligible_for_available_modes: 2
- Missing sphere values were NOT fabricated. Records with missing/unparseable sphere were excluded from supervised regression/classification metrics but retained in full inventory and used in unsupervised/semi-supervised feature learning where features were usable.

## 4. Validation / leakage controls

- GroupKFold by `leakage_group_id` (union-find over parsed participant ID and measurement-group ID). Records sharing participant IDs or identical measurement groups cannot leak across train/test folds.
- Sample weighting: `train_weight = same_pid_eye_meas_weight * inv_group_weight`, floor 1e-3. Reduces distortion from repeated identical measurements/copies while retaining records.
- Limitation: cross-ID identical measurements with conflicting targets remain ambiguous; retained for transparency, but they can degrade supervised learning and make CV estimates noisy. The comparison below may reflect data-quality/conflict effects, not only model quality.

## 5. Model performance (full-dataset CV)

### Regression
| Model | MAE | RMSE | R2 |
|---|---:|---:|---:|
| CatBoostRegressor | 0.9877±0.2210 | 2.4913±1.9952 | 0.3314±0.2935 |
| ExtraTreesRegressor | 1.0748±0.2225 | 3.1371±1.8608 | -0.3863±1.0485 |
| RandomForestRegressor | 0.9783±0.2523 | 2.6475±1.9223 | 0.1773±0.3558 |
| Ridge | 1.1970±0.1995 | 2.6876±1.9146 | 0.1582±0.3812 |
| XGBRegressor | 1.0909±0.1839 | 2.9010±1.8427 | -0.1038±0.6784 |

### Classification
| Model | Acc | Sens | Spec | Prec | F1 | ROC-AUC | PR-AUC | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LogisticRegression | 0.8851 | 0.9130 | 0.8580 | 0.8635 | 0.8852 | 0.9236 | 0.8964 | 0.1015 |
| RandomForestClassifier | 0.8578 | 0.9314 | 0.7794 | 0.8404 | 0.8745 | 0.9266 | 0.9014 | 0.1035 |
| XGBClassifier | 0.8733 | 0.9166 | 0.8264 | 0.8526 | 0.8795 | 0.9260 | 0.9066 | 0.1084 |

## 6. Comparison vs PRIMARY Phase 3

- Best full-dataset regression: **RandomForestRegressor** MAE 0.9783, RMSE 2.6475, R2 0.1773.
- Best PRIMARY Phase 3 regression: **UV2** MAE 0.6348, RMSE 0.9789, R2 0.7583.
- Best full-dataset classification: **LogisticRegression** Acc 0.8851, F1 0.8852, ROC-AUC 0.9236, PR-AUC 0.8964, Brier 0.1015.
- Best PRIMARY Phase 3 classification: **Random_Forest** Acc 0.9177, F1 0.9384, ROC-AUC 0.9711, PR-AUC 0.9833, Brier 0.0613.

**Interpretation:** The full-dataset experiment increases coverage but does **not** show genuine performance improvement over the frozen PRIMARY Phase 3 baseline. Degradation is plausible due to conflicting labels in cross-ID identical-measurement groups, heterogeneous provenance, and stricter leakage-group CV. This is an experimental coverage result, not a deployment upgrade.

## 7. Unsupervised/semi-supervised

- Unsupervised PCA+KMeans fit on 958 feature-usable records; artifacts saved. Semi-supervised self-training demo: {"labeled_n": 933, "unlabeled_n": 25, "method": "self_training_logistic_regression", "note": "Semi-supervised demo; unlabeled predictions are NOT ground truth and are excluded from supervised metrics.", "confident_pseudolabels": 11, "retrained_on_confident_pseudolabels": true}. Pseudolabels are not ground truth and excluded from supervised metrics.

## 8. HTML v3 suitability

- **Not suitable for HTML v3 integration at this time.** The full-dataset model does not outperform the frozen PRIMARY baseline on key supervised metrics and includes unresolved identity/target conflicts. Do not modify HTML v3.

## 9. Artifacts

- `experiments/full_dataset_v1/artifacts/build_summary.json`
- `experiments/full_dataset_v1/artifacts/classification_fold_metrics.csv`
- `experiments/full_dataset_v1/artifacts/classification_metrics_summary.csv`
- `experiments/full_dataset_v1/artifacts/record_weights.csv`
- `experiments/full_dataset_v1/artifacts/regression_fold_metrics.csv`
- `experiments/full_dataset_v1/artifacts/regression_metrics_summary.csv`
- `experiments/full_dataset_v1/artifacts/semisupervised_summary.json`
- `experiments/full_dataset_v1/folds/classification_fold_assignment.csv`
- `experiments/full_dataset_v1/folds/regression_fold_assignment.csv`
- `experiments/full_dataset_v1/full_958_file_dataset.csv`
- `experiments/full_dataset_v1/full_dataset_model_metrics.json`
- `experiments/full_dataset_v1/full_dataset_prediction_analysis.csv`
- `experiments/full_dataset_v1/full_dataset_training_eligibility.csv`
- `experiments/full_dataset_v1/models/cls_LogisticRegression.joblib`
- `experiments/full_dataset_v1/models/cls_RandomForestClassifier.joblib`
- `experiments/full_dataset_v1/models/cls_XGBClassifier.joblib`
- `experiments/full_dataset_v1/models/reg_CatBoostRegressor.joblib`
- `experiments/full_dataset_v1/models/reg_ExtraTreesRegressor.joblib`
- `experiments/full_dataset_v1/models/reg_RandomForestRegressor.joblib`
- `experiments/full_dataset_v1/models/reg_Ridge.joblib`
- `experiments/full_dataset_v1/models/reg_XGBRegressor.joblib`
- `experiments/full_dataset_v1/models/ssl_logreg_self_training.joblib`
- `experiments/full_dataset_v1/models/unsup_pca_kmeans.joblib`
- `experiments/full_dataset_v1/predictions/classification_cv_predictions.csv`
- `experiments/full_dataset_v1/predictions/regression_cv_predictions.csv`
- `experiments/full_dataset_v1/predictions/semisupervised_pseudolabels.csv`
- `experiments/full_dataset_v1/predictions/unsupervised_pca_kmeans.csv`
- `experiments/full_dataset_v1/primary_vs_full_dataset_comparison.csv`
