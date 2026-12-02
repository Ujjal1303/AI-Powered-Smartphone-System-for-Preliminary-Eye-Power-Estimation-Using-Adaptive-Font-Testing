# Historical Undersampling Audit (Phase B)

- Generated: 2026-11-29T00:56:27
- Read-only audit. No training, no figure generation, no modification of historical artifacts.
- Archive verified: E:\VisionScreen_Archives\VisionScreen_PreCleanRestart_20261129_004349

## Summary

- **Unauthorized random undersampling (RandomUnderSampler/NearMiss/DataFrame.sample/class downsampling) detected in executed training:** **NO evidence found** in Phase 3, V1, V1.1, V1.2 training code/outputs.
- **XGBoost `subsample`/tree subsampling:** present as model hyperparameter (internal row sampling per tree), not dataset undersampling. Not an unauthorized exclusion of eligible records.
- **`drop_duplicates`:** used for checkpoint/report deduplication and audit table generation; not for removing eligible training records.
- **PRIMARY dataset construction (build_dataset.py):** intentionally excluded 667/958 files from PRIMARY cohort (cross-ID duplicate-content, conflicts, missing/unparseable/out-of-scope/invalid). This was a conservative documented design choice, not random undersampling; it does reduce full-eligible coverage for the user’s full-dataset objective.
- **Full Dataset V1/V1.2:** used all supervised-eligible records (941 reg / 933 cls) in their respective arms/designs; 17 records excluded from supervised metrics only due missing/unparseable target/label (justified). V1.2 Arm C excluded conflict groups by explicit sensitivity-arm design.
- **Phase 4/4.1/5/5.1:** audit/deployment scripts; no training undersampling detected.

## Key evidence

- `src/phase3_full_run1.py` uses all 291 PRIMARY rows via GroupKFold; predictions 4074 rows = 291 eyes * 14 model-task outputs; no sampling calls.
- `experiments/full_dataset_v1/artifacts/build_summary.json`: 958 files, 941 reg eligible, 933 cls eligible, 17 not supervised-eligible.
- `experiments/full_dataset_v1_2/artifacts/common_test_fold_metrics.csv`: Arm B/D train counts 879-884 reg / 871-876 cls; Arm A 236-241; Arm C 642-649 reg / 656-661 cls.
- No `imblearn`, `RandomUnderSampler`, `NearMiss`, or `DataFrame.sample` training-population reduction found in src/experiments code paths (scan recorded in historical_sampling_operations.csv).

## Consequences

- Historical PRIMARY Phase 3 metrics: **usable for PRIMARY-cohort claims**; not contaminated by random undersampling. They do not satisfy the full-958-file objective.
- Full Dataset V1/V1.2: **no unauthorized undersampling detected**; prior degradation/confounding was due to conflicts/provenance/leakage-group imbalance and comparability limits, as previously reported.
- Before clean retraining: freeze protocol requiring all 941 reg / 933 cls eligible records in primary full-data arm; no random/class/participant/record undersampling; explicit documentation for any legitimate exclusion (missing target only).

## Required correction before clean retraining

- Use explicit full-eligible training population manifest (941/933) with per-record inclusion/exclusion reason.
- Forbid RandomUnderSampler/NearMiss/DataFrame.sample/max_samples/train_size truncation in training path; add automated check.
- Keep conflict groups in primary full-data arm; handle via documented weighting/sensitivity arms only.
- Use defensible leakage-safe validation (common-test or feasible grouped design) with predeclared feasibility gate.
