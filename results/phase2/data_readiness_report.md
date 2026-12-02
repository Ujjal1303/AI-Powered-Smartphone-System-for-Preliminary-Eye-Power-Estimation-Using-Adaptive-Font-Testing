# Phase 2 Data Readiness Report

**Status:** READY FOR PROTOCOL REVIEW; NOT APPROVED FOR TRAINING EXECUTION.

## Dataset Selected
- **MAX_VALID_INDEPENDENT** (A+C conservative): 149 participants, 291 eyes.
- Source alignment: `complete_file_inventory.xlsx` rows with `can_safely_include_in_primary=yes` == 291; matches `data/processed/eye_level_dataset.csv`.
- Preserved comparison datasets: PRIMARY, SENSITIVITY, SENS_B.

## Class Distribution (locked -0.50 D)
- Myopia (`sphere <= -0.50`): 190 eyes
- Normal (`sphere > -0.50`): 101 eyes
- Hyperopia/out-of-scope: 0 in MAX_VALID_INDEPENDENT

## Historical cutoff sensitivity (-0.25 D)
- Myopia@-0.25: 211, Normal@-0.25: 80
- 21/291 eyes change label at -0.50; listed in `protocol_freeze.md` and `fold_assignment.csv` (`y_m025` vs `y_m050`).

## Fold Assignment Readiness
- File: `results/phase2/fold_assignment.csv` (291 rows).
- Outer 5-fold StratifiedGroupKFold, participant-grouped, random_state=42.
- Participant counts per outer test fold: {1:30,2:30,3:30,4:30,5:29}.
- Eye counts per outer test fold: {1:58,2:59,3:58,4:59,5:57}.
- No participant overlap between outer train/test folds (asserted).

## Leakage / Integrity Checks
- Both eyes grouped by participant_id: YES.
- Quarantined ambiguous cross-ID identical-measurement records excluded: YES.
- Confirmed duplicates/copies excluded from primary: YES.
- Conflicting identity/label/sphere records excluded or quarantined: YES.
- Clinical targets excluded from features: REQUIRED by protocol.
- Old overlapping holdout: NOT independent; excluded from Phase 2 final validation claims.

## Feature / Artifact Readiness
- Canonical baseline features (11): `near_min_font, near_accuracy, near_response_time, latency_slope, far_min_font, far_accuracy, far_response_time, far_latency_slope, age, cs_factor, A_max`.
- UV1: uses NEAR/FAR/CTX/GAPS views; original architecture preserved.
- UV2: original HybridUV2 architecture preserved; fellow-eye features allowed only with same-split lookup and no fellow labels/sphere/diagnosis. v3 defaults and run_uv_v2 selected config differences documented.
- MLP: present in v3; requires TF/Keras compatibility check before execution.

## Blocking / Cautions Before Execution
1. **Approval required** before any training.
2. **Cutoff lock**: implement -0.50 D consistently in all model wrappers; remove v3 -0.25 monkeypatch behavior for Phase 2 runs.
3. **Independent external validation** still absent; nested CV is internal evidence only.
4. **UV2 config fairness**: decide and pre-register whether to use v3 default HybridUV2 config, run_uv_v2 selected config, or inner-CV-selected config; do not cherry-pick post hoc.
5. **Calibration/threshold selection** must be nested/inner-fold only.

## Readiness Verdict
- Protocol/data prep: **READY**
- Training execution: **NOT AUTHORIZED**
