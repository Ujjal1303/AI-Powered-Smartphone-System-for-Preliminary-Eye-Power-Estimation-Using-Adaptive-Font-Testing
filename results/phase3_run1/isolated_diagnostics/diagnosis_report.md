# Phase 3.1/3.2 Isolated Diagnosis Report

Generated: 2026-11-28T02:25:42

## Scope
- Isolated diagnosis for regression outer fold 1 only after confirmation_reg_fold1 failed post-MLP.
- No full Phase 3 run. No other folds. No hyperparameter/architecture/cutoff/data changes.

## Confirmed Findings (evidence-backed)

1. **Confirmation run stopped after MLP completion.**
   - Evidence: `results/phase3_run1/confirmation_reg_fold1/stdout.log` last model event: `[2026-11-28T01:59:20] model_done {'task':'reg','outer_fold':1,'model':'MLP','sec':9.26,'gpu':False}`.
   - No `UV1 model_done/failed`, no `UV2 model_done/failed`, no save/checkpoint/final event. `stderr.log` has only TF oneDNN/cpu_feature_guard info, no traceback. `exit_code.txt` missing. Python process absent; GPU idle after stall.

2. **UV1 isolated fit/predict/save/reopen PASS on exact fold 1.**
   - Evidence: `uv1_stdout4.log`, `uv1_exit_code4.txt`=0.
   - Fold: n_tr=233, n_te=58, tr_pids=119, te_pids=30, overlap=[].
   - UV1 fit 4.26s, predict 58 rows, pred col `sphere_pred`, head [-2.9847,-2.8101,-0.9938,-1.8386,-4.3915].
   - Saved `uv1_fold1_model.joblib` (21,304,000 bytes), `uv1_fold1_predictions.csv` (2090 bytes).
   - Reloaded model prediction max abs diff = `8.881784197001252e-16`.

3. **UV2 isolated fit/predict/save/reopen PASS on exact fold 1 with frozen selected candidate.**
   - Evidence: `uv2_stdout2.log`, `uv2_exit_code2.txt`=0.
   - Selected candidate: `uv2_run_uv2_selected` (verified by inner-CV in same isolated script: MAE 0.62053 vs v3default 0.64944).
   - RAW_V2 resolved to 30 extra cols, `extra_ff=True`, learners `[et,rf,xgb]`, meta ridge; features [233,43]/[58,43].
   - Fit 3.78s, predict 58 rows, pred col `sphere_pred`, head [-3.1651,-2.8862,-1.7131,-1.8894,-3.8920].
   - Saved `uv2_fold1_model.joblib` (8,075,669 bytes), `uv2_fold1_predictions.csv` (2092 bytes).
   - Reloaded model prediction max abs diff = `8.881784197001252e-16`.

4. **Integrated pipeline execution order places UV1 immediately after MLP.**
   - Evidence: `src/phase3_run1_train.py` `specs` order in `make_reg_models`: Baseline_mean, Linear_Regression, Random_Forest, XGBoost, MLP, UV1, UV2. Loop logs `model_done` only after successful fit/predict/record append (lines ~492-519). Exceptions should log `model_failed` with traceback (lines ~528-532).
   - Absence of UV1 done/failed implies failure before `model_done` and either before/without `model_failed` being flushed, or native process termination.

5. **Original RAW_V2 sentinel bug and save_artifacts guard bug were fixed earlier.**
   - Evidence: Phase 3 debug runs and patched `src/phase3_run1_train.py`. Isolated UV2 confirms RAW_V2 resolution path works.

## Suspected Causes (NOT confirmed)

- **TensorFlow/MLP native interaction:** MLP uses TF/Keras on CPU; UV1/UV2 also use TF/Keras components internally. A stale TF session/thread/graph state or native-library conflict after MLP could cause silent crash/hang. *Not confirmed* - isolated UV1/UV2 passed when run in own process; integrated post-MLP state not reproduced.
- **Native library/thread termination:** process may have been killed by native code without Python traceback. *Not confirmed* - no faulthandler dump, no Windows error event captured in logs.
- **Memory/resource exhaustion:** unlikely given GPU idle and isolated runs pass; *not confirmed*.
- **Exception swallowed before flush:** code has broad try/except around model fit and should record `model_failed`; no such record observed. *Not confirmed*.

## Ruled Out / De-prioritized

- UV1/UV2 algorithmic incompatibility with fold 1 data: ruled out by isolated PASS.
- RAW_V2 sentinel resolution: ruled out by isolated UV2 PASS.
- Save serialization of UV1/UV2 predictions/models: ruled out by isolated save/reopen PASS.
- Frozen config/cutoff/fold assignment mismatch: fold counts and selection match.

## Required Next Diagnostic Action
- Instrument integrated pipeline with pre/post-MLP-UV1 markers, faulthandler periodic dumps, thread stack capture, explicit flush, and per-stage try/except with traceback logging; rerun only reg fold 1 integrated confirmation. (Implemented in Part B/C and executed as confirmation_reg_fold1_v2.)
