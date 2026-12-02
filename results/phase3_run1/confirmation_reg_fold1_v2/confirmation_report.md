# Confirmation Report - reg outer fold 1 v2

## Result: **FAIL** (pipeline completed model stages but failed in save_artifacts; partial artifacts recovered)

## Configuration
- Task: reg, outer fold 1 only
- n_tr=233, n_te=58, 291 rows/149 participants, myopia_m050=190 normal_m050=101
- seed=42, cutoff=-0.50, frozen UV2 candidates, Phase 2 fold/schema
- Integrated sequence: Baseline_mean, Linear_Regression, Random_Forest, XGBoost, MLP, UV1, UV2 -> save_artifacts

## Execution Evidence
- Exit code: 1 (`exit_code.txt`)
- All 7 model stages completed and logged `model_done` in `stdout.log`/`logs/execution_trace.log`: Baseline_mean 0.0s, Linear_Regression 0.0s, Random_Forest 0.19s, XGBoost 0.44s gpu=True, MLP 11.33s gpu=False, UV1 4.32s, UV2 9.17s gpu=True.
- UV2 selected: `uv2_run_uv2_selected`.
- Transition markers present: `transition_mlp_to_uv1`, `transition_uv1_to_uv2`, UV1/UV2 init/fit/predict start/done stages.
- MLP TF cleanup executed (`mlp_tf_cleanup_start/done`) - documented, no hyperparam/arch/cutoff change.
- Monitor/faulthandler/thread dumps active (`logs/faulthandler.log`, `logs/thread_dump_live.txt`, `logs/gpu_events*.json`).

## Failure
- `save_artifacts` failed at paired UV1/UV2 step with `pandas.errors.EmptyDataError: No columns to parse from file` when reading `participant_level_cls.csv` (empty because run was reg-only). Traceback in `stderr.log` and `logs/save_artifacts_traceback.txt`.
- This is a save_artifacts bug exposed by reg-only run; model training/prediction stages completed.

## Artifacts Recovered/Verified
- `fold1_predictions.csv`: 406 rows, 7 models x 58 test eyes, reopened OK.
- `fold1_metrics.json`: 7 model rows for outer fold 1, reopened OK.
- `selected_uv2_config.json`: reopened OK.
- `checkpoint_manifest.json`: includes checks/reopen.
- Raw logs: `stdout.log`, `stderr.log`, `logs/execution_trace.log`, `run_wrapper.log`, `exit_code.txt`.

## Fold 1 Metrics (from fold1_metrics.json)

- Baseline_mean: MAE=1.598768, RMSE=2.058640, R2=-0.012540, MedAE=1.551073, within0.50D=0.206897
- Linear_Regression: MAE=0.744330, RMSE=1.162743, R2=0.676988, MedAE=0.418094, within0.50D=0.568966
- MLP: MAE=0.674812, RMSE=1.106714, R2=0.707368, MedAE=0.328097, within0.50D=0.620690
- Random_Forest: MAE=0.616901, RMSE=1.007154, R2=0.757650, MedAE=0.312500, within0.50D=0.637931
- UV1: MAE=0.669410, RMSE=1.106995, R2=0.707219, MedAE=0.324704, within0.50D=0.603448
- UV2: MAE=0.630063, RMSE=1.089286, R2=0.716511, MedAE=0.254103, within0.50D=0.637931
- XGBoost: MAE=0.646817, RMSE=1.092184, R2=0.715001, MedAE=0.296815, within0.50D=0.637931

## Verdict
**FAIL** for confirmation criteria as-run because process exited non-zero and save_artifacts did not complete cleanly. **Model-stage completion PASS** (all 7 models including UV1/UV2 produced predictions). Requires save_artifacts reg-only guard fix and rerun confirmation before full Phase 3.

## Restrictions Honored
- No full Phase 3. No other folds. No hyperparam/architecture/cutoff changes. No original dataset/model overwrites. Previous outputs preserved.