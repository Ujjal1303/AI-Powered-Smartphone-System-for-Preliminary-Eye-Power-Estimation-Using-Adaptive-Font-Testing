# Phase 2 Evaluation Protocol (Frozen, Not Executed)

## Design
Nested participant-level cross-validation on `MAX_VALID_INDEPENDENT` only.

### Outer loop (unbiased evaluation)
- `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)`
- Group: `participant_id`
- Stratification: participant-level label at locked cutoff (`myopia` if any included eye sphere <= -0.50 D else `normal`)
- Unit of leakage prevention: participant. Both eyes of a participant are always in the same outer fold.
- Output: per-fold predictions, per-participant errors, aggregate metrics with fold mean?std and participant-level bootstrap CIs.

### Inner loop (model selection / hyperparameter tuning; only if/when approved)
- `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)` within outer-train participants only.
- No outer-test participant may appear in any inner train/validation split.
- Hyperparameter selection, threshold selection, calibration selection, and feature selection occur only in inner folds.
- Final selected config per outer fold is refit on outer-train and evaluated once on outer-test.

## Preprocessing / Leakage Guards
- Imputation: median, fit on training partition only.
- Clipping: ?3? for latency slopes only, bounds from training partition only.
- Scaling: StandardScaler fit on training partition only.
- Feature selection: fit on training partition only.
- No target encoding using test/outer-fold labels.
- No clinical target leakage: `sphere`, `label`, diagnosis, power fields excluded from inputs.
- UV2 fellow-eye features: built only from rows available in the current training/evaluation partition; lookup by participant+eye within that partition; missing fellow -> NaN then train-median impute. Both eyes grouped prevents cross-participant leakage.
- Duplicate-content guard: MAX_VALID_INDEPENDENT already excludes ambiguous cross-ID identical-measurement clusters; SENSITIVITY analyses must group by content_cluster_id.

## Targets
- Regression: `sphere` (D).
- Classification: `label_m050` where myopia=`sphere<=-0.50`, normal=`sphere>-0.50` (and <+0.50 in scope).

## Metrics
### Regression
- MAE, RMSE, R2, MedianAE
- within ?0.25 D, within ?0.50 D
- fold mean?std
- participant-level bootstrap 95% CI (resample participants)

### Classification
- Accuracy, Precision, Recall/Sensitivity, Specificity, F1, ROC-AUC, PR-AUC, Brier score
- Confusion matrix
- participant-level bootstrap 95% CI

## Statistical Comparison (UV1 vs UV2)
- Paired by participant (or participant-fold aggregate) on identical outer splits.
- Use bootstrap CI for mean difference and Wilcoxon signed-rank or paired bootstrap p-value as appropriate.
- Report effect size and confidence intervals, not only p-values.

## Holdout Policy
- Old overlapping holdout is invalid as independent external validation and must not be used as final proof.
- Final external validation requires a new prospective participant cohort, or independent temporal/site cohort, with pre-registered protocol.

## Execution Status
Not executed. This document freezes intended protocol; scripts/configs must be reviewed before training.
