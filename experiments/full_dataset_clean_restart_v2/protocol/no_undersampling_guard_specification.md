# No-Undersampling Guard Specification

## Hard-fail checks
1. `count(regression_eligible_in_manifest) == 941`
2. `count(classification_eligible_in_manifest) == 933`
3. For primary full-data arm, every eligible record appears in exactly one fold's test set (if LOO/component CV) or is accounted for as train/test per fold with no missing eligible rows except documented test holdout.
4. No `RandomUnderSampler`, `NearMiss`, `imblearn` undersampling, `DataFrame.sample` for training reduction, `train_size` truncation, or row caps in training scripts.
5. XGBoost `subsample==1.0` in primary config; RandomForest `bootstrap==False` in primary config.
6. No participant/measurement-group/hash leakage between train and test.
7. Training population counts logged per fold and compared to manifest.

## Audit artifacts
- `training_population_manifest.csv` (per record disposition)
- `fold_population_counts.json`
- `sampling_guard_report.json` with PASS/FAIL and offending lines if any.
