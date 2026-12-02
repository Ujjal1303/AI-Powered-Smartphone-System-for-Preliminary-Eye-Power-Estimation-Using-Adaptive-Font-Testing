# Data summary - eye-level dataset

## Primary vs sensitivity

- duplicate-content files: 610, clusters: 69, largest cluster: 26, affected participants: 268
- PRIMARY included participants: 149, eyes: 291 (myopia 211 / normal 80)
- SENSITIVITY included participants: 377, eyes: 745 (myopia 418 / normal 327)

## PRIMARY sphere power (D)

- min: -8.00 | max: 0.00 | mean: -1.903 | std: 2.100 | median: -1.25

## SENSITIVITY sphere power (D)

- min: -8.00 | max: 0.00 | mean: -1.467 | std: 1.971 | median: -0.50

## Notes

- One row per EYE (`p<id>_right`, `p<id>_left`); each row carries that eye's own near_*/far_* test features.
- `group_folder` and `diagnosis` are metadata; never model features.
- Blank min_font + all correct = 0 encoded as failed-all-sizes: sentinel 10 mm near / 20 mm far and near_failed_all/far_failed_all = 1.
- PRIMARY excludes all cross-ID duplicate 46-col measurement-content files (copy/unknown ownership); sensitivity includes them but cluster-grouped splits.
- No imputation/invention at build time; diagnosis from Blank Quiz (Responses).xlsx only; label.xlsx audit-only.