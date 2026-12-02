# Retraining Recommendation

**STOP: Do not retrain until explicit approval.**

## Preconditions
1. Use `MAX_VALID_INDEPENDENT` only (A+C: no confirmed duplicates, no ambiguous cross-ID identical-measurement clusters as independent records).
2. Lock label definition: report both `-0.25D` (screening) and `-0.50D` (clinical) or pre-register primary; do not monkeypatch silently.
3. Create true independent holdout (prospective/temporal/site) before model selection. Do not reuse CV participants as "external" holdout.
4. Freeze feature schema (`FEATURE_COLS` + any UV2 extras) and document any deterministic derived features.

## Protocol
- Participant-level StratifiedGroupKFold for CV; nested CV for any tuning.
- Fit imputer/clip/scaler/encoders/threshold selection inside training fold only.
- Evaluate UV1, UV2, RF, XGB, LR, MLP with identical splits and cutoff.
- Log random seeds, package versions, data hash, config, and artifact hash.
- Save new artifacts in versioned directory; never overwrite existing `models/`.

## Required reports before accepting retrained model
- Fold-mean + pooled OOF + independent holdout metrics with CIs.
- Calibration (Brier/ECE/bin counts), confusion matrices, error by subgroup (age, power bin, quality flags) with n.
- Leakage checklist and data manifest.
- UV1 vs UV2 fair comparison table.

## Data still needed
- Independent validation cohort with verified provenance and same acquisition protocol.
