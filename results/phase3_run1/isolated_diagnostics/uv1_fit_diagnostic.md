# UV1 Isolated Fit Diagnostic

Generated: 2026-11-28T02:25:42

## Configuration
- Task: regression, outer fold 1 only.
- Fold: 233 train eyes / 58 test eyes, 119/30 participants, participant overlap 0.
- Seed 42, cutoff -0.50D.
- Model: `uv_model.UVModel` (original architecture).

## Evidence
- Script: `results/phase3_run1/isolated_diagnostics/run_isolated_diag.py uv1`
- Logs: `uv1_stdout4.log`, `uv1_stderr4.log`, exit code `0` (`uv1_exit_code4.txt`).
- Previous attempts in same script had diagnostic harness bugs (wrong preprocess API, wrong pred column) - fixed; final run passed.

## Observed Stages
| Stage | Result | Evidence |
|---|---:|---|
| Data/fold load | PASS | n_tr=233 n_te=58 overlap=[] |
| UV2 selection in script | PASS | selected `uv2_run_uv2_selected` |
| UV1 init/create | PASS | `uv1_model_created` |
| UV1 fit | PASS | 4.26s |
| UV1 predict | PASS | 58 rows, col `sphere_pred`, head [-2.9847202948497467,-2.810088620520819,-0.9938495110685455,-1.8385512087374838,-4.3914965470565415] |
| Save model | PASS | `uv1_fold1_model.joblib`, 21,304,000 bytes |
| Save predictions | PASS | `uv1_fold1_predictions.csv`, 2,090 bytes |
| Reopen/compare | PASS | max abs diff 8.881784197001252e-16 |

## Conclusion
UV1 outer-fit on frozen fold 1 is **not** the intrinsic failure cause. Integrated pipeline failure occurs elsewhere.
