# UV2 Isolated Fit Diagnostic

Generated: 2026-11-28T02:25:42

## Configuration
- Task: regression, outer fold 1 only.
- Fold: 233/58 eyes, 119/30 participants, overlap 0.
- Seed 42, cutoff -0.50D.
- Model: `uv_model_v2.HybridUV2` (original architecture).
- Frozen selected candidate: `uv2_run_uv2_selected` (inner-CV MAE 0.6205304446166934 vs 0.6494414078684592).
- RAW_V2 resolved to 30 extra cols; extra_ff=True; learners [et,rf,xgb]; meta ridge.

## Evidence
- Script: `run_isolated_diag.py uv2`
- Logs: `uv2_stdout2.log`, `uv2_stderr2.log`, exit code `0`.
- Initial UV2 diagnostic attempt failed due harness bug (`resolve_extra_cols` missing) - fixed to use `raw_v2_extra_cols`; final run passed.

## Observed Stages
| Stage | Result | Evidence |
|---|---:|---|
| Candidate resolved | PASS | RAW_V2 -> 30 cols, extra_ff=True |
| Feature prep | PASS | Xtr_h [233,43], Xte_h [58,43] |
| GPU patch | PASS | `_patch_uv2_gpu(enable=True)` applied/restored |
| UV2 fit | PASS | 3.78s |
| UV2 predict | PASS | 58 rows, col `sphere_pred`, head [-3.1650878462172676,-2.8861595862418477,-1.7130502391983118,-1.889383495508802,-3.8920455662968254] |
| Save model | PASS | `uv2_fold1_model.joblib`, 8,075,669 bytes |
| Save predictions | PASS | `uv2_fold1_predictions.csv`, 2,092 bytes |
| Reopen/compare | PASS | max abs diff 8.881784197001252e-16 |

## Conclusion
UV2 outer-fit/save on frozen fold 1 is **not** the intrinsic failure cause.
