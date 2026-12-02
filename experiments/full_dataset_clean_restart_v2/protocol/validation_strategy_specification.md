# Validation Strategy Specification

## Selected primary strategy
**PRIMARY-anchored common-test evaluation** using original Phase 3 outer-fold test assignments (5 folds preserved). For each fold, test set = canonical PRIMARY records assigned to that fold; training set = all eligible records not touching test participant ID, measurement group, or measurement hash/leakage group.

## Why
- Preserves identical held-out PRIMARY test records across arms (fair common test).
- Avoids splitting the 374-record giant connected component.
- Prior feasibility check showed balanced 5-fold GroupKFold over all expanded leakage groups infeasible due giant component.

## Leakage controls
- Exclude any training record sharing participant ID, measurement_group_id, or measurement_hash with test.
- Keep connected components intact.
- Fit imputation/scaling/feature engineering on training fold only.
- No test labels used for model selection.

## Limitations
- Not a reproduction of Phase 3 nested CV.
- Fold-level paired comparison n=5; limited statistical power.
- Expanded training includes conflicted/ambiguous-provenance records; interpret improvements cautiously.

## Secondary reporting
- Component-aware diagnostics, conflict-group error analysis, participant/eye/measurement-group performance.
- Feasible GroupKFold only if predeclared balance/feasibility gate passes; never force by splitting/discarding.
