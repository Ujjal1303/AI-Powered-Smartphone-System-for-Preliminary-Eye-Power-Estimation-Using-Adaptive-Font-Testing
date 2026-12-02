# Controlled Experiment Recommendation

## Recommended next comparison (do not run yet)

Use identical model families, identical preprocessing, identical metric computation, and leakage-safe grouping where feasible. Report MAE/RMSE/R2/Acc/Sens/Spec/Prec/F1/ROC-AUC/PR-AUC/Brier.

| Arm | Cohort | Grouping | Weighting | Purpose |
|---|---|---|---|---|
| A. PRIMARY baseline | Frozen PRIMARY 149 participants / 291 eyes | Participant-grouped CV as in Phase 3 | None/default | Baseline reference |
| B. Expanded eligible | All 958-file supervised-eligible records (941 reg / 933 cls) | Union leakage group (participant ID union measurement group) | Current weighting | Quantify effect of expanded noisy cohort |
| C. Expanded, conflicts excluded | Expanded eligible minus measurement groups with target sphere/class conflicts across retained supervised labels | Union leakage group | Default or mild | Isolate target-conflict harm |
| D. Expanded, documented weighting | Same as B or C | Union leakage group | Compare none vs same-ID-dup 1/n vs inv-group vs combined | Isolate weighting effect |

## Required controls
- Same feature set, imputation/scaling, random seeds, fold count policy, and model hyperparameter search budget.
- Same target definition and frozen -0.50 D threshold.
- Separate reporting: all eligible rows; conflict-free subset; exact-duplicate-variant sensitivity.
- Report group-size/fold composition and effective sample weight mass.
- Do not interpret B vs A as fair unless grouping/independence assumptions are aligned; A uses participant grouping on cleaner cohort, B uses union-group on connected/conflicted cohort.

## Decision rule
- Promote only if an expanded arm improves or matches PRIMARY on key metrics without relying on duplicated/conflicted evidence and passes leakage audit.
