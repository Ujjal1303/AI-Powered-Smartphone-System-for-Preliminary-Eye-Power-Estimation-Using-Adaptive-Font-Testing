# Clean Training Protocol (Full Dataset Clean Restart V2)

- Generated: 2026-11-29T01:00:27
- Status: **PROTOCOL ONLY - NO TRAINING EXECUTED**
- Archive: `E:\VisionScreen_Archives\VisionScreen_PreCleanRestart_20261129_004349`
- Prior audit: `experiments/phaseB_historical_sampling_audit/`

## Objective
Use all eligible original participant data without unauthorized undersampling to develop better VisionScreen prediction models for future HTML v3 integration consideration.

## Frozen dataset population
- Original raw files: 958 (566 myopia, 392 normal), 430 unique parsed PIDs.
- Supervised regression eligible: **941**. Supervised classification eligible: **933**. Regression-only OOS: **8**. Missing/unparseable supervised target: **17**.
- All 958 retained in inventory. Missing targets not fabricated.
- Primary arms include all 941/933 eligible records; 17 excluded only from supervised metrics due no ground truth (documented).

## No-undersampling policy (primary)
Forbidden: RandomUnderSampler, NearMiss, majority-class downsampling, random row deletion, participant/eye/group undersampling, hidden sample-size limits, undocumented filtering, unnecessary duplicate removal. Legitimate held-out test exclusion is allowed and documented per fold.

## Algorithm sampling (primary)
- XGBoost: `subsample=1.0` (row subsampling disabled). Feature subsampling `colsample_bytree` documented separately.
- RandomForest: `bootstrap=False` for primary no-row-subsampling config. Sensitivity arm may compare bootstrap separately.
- Ridge/LogReg: no row sampling.
- UV1/UV2: preserve architecture/feature schema; no unauthorized row undersampling.

## Targets
- Regression: verified continuous `sphere_parsed`.
- Classification: frozen threshold `sphere <= -0.50 D` = myopia positive.
- Regression-only OOS records kept separate from classification.

## Validation
- Primary: PRIMARY-anchored common-test on original Phase 3 outer folds (all 5 preserved). Expanded training uses all eligible records not touching test leakage groups. Giant connected component kept intact.
- No connected measurement-group split. No test leakage into preprocessing/hyperparameter selection.
- Secondary: leakage-group/component-aware reporting; do not force balanced GroupKFold by splitting/discarding large components.

## Safeguards
Automated checks fail on: missing eligible records, unauthorized undersampling, train-count mismatch vs manifest, participant/measurement/hash leakage, test-fit preprocessing, original artifact modification.

## Unresolved risks
- 32 sphere-conflict / 25 class-conflict identical-measurement groups remain in primary arm (documented, not silently removed).
- 69 cross-ID identical-measurement groups have unknown provenance.
- Large connected component makes balanced 5-fold expanded CV infeasible; common-test is primary defensible design but not Phase 3 nested-CV reproduction.
