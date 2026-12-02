# Training Readiness Checklist (Phase 2.1)

## Preflight Checks
- [x] Dataset load: `data/processed/eye_level_dataset.csv` (291 rows, 149 participants) and `results/phase2/fold_assignment.csv` loaded.
- [x] Feature schema: 11 canonical FEATURE_COLS validated after v3-compatible rename/derivation.
- [x] Fold generation: outer 5 folds present, inner 5 folds present.
- [x] Train/test separation assertions: no participant overlap in any outer fold.
- [x] Both eyes remain together: participant_id not split across outer folds.
- [x] Preprocessing pipeline construction: `fit_transforms` builds imputer/clip/scaler/transform (no model fit).
- [x] Model import checks: uv_model, uv_model_v2, sklearn, xgboost, catboost, tensorflow OK.
- [x] UV1/UV2 feature dimension checks: UV1/UV2 modules load, UV2 default feature cols=31, UV1 cutoff=-0.5, UV2 cutoff=-0.5.
- [x] MLP compatibility checks: TF 2.16.1/Keras 3.12.4, CPU available, GPU none, input_dim=11 build/compile OK.

## Frozen Decisions
- [x] MYOPIA_CUTOFF = -0.50 D locked.
- [x] MAX_VALID_INDEPENDENT primary dataset locked.
- [x] Nested participant-level CV locked.
- [x] UV2 config freeze documented (`uv2_config_freeze.yaml`).
- [x] UV2 original architecture preserved.

## Stratification / Data Notes
- [x] 3 participants have conflicting eye-level -0.50 labels (87: -0.5/-0.35; 307: -0.5/0.0; 311: -0.5/-0.25). **No eyes discarded.**
- [x] Participant-level stratification rule documented: participant labeled myopia if any included eye has sphere <= -0.50 D; used for StratifiedGroupKFold grouping/strata. Eye-level labels remain per-eye.
- [x] Fold class distributions reported in `fold_validation.xlsx`.

## Remaining Before Training Execution
- [ ] Explicit user approval to start training.
- [ ] Pre-register UV2 candidate selection rule (use frozen candidate set + inner CV only).
- [ ] Implement Phase 2 training script in new versioned path (no overwrite existing scripts).
- [ ] Add execution manifest/logging and versioned output dirs for new artifacts.
- [ ] Confirm independent external validation cohort plan (not required for nested CV run, required for external validation claim).

## Verdict
**CONDITIONAL GO** - dry-run checks pass; training may proceed only after explicit approval and script/versioning safeguards above.
