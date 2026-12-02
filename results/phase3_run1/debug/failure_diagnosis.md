# Phase 3 Run 1 - Failure Diagnosis

## Scope
- Investigated existing failed run (PID 5944) and performed limited diagnostic runs on regression outer fold 1 only.
- No full training restarted. No existing models/data/results overwritten.

## 1) Original PID 5944 Failure (Observed Evidence)
- **Status:** PID 5944 not running (tasklist/Get-Process/CIM negative).
- **Last stdout:** `results/phase3_run1/logs/stdout.log` ends at 2026-11-28T01:31:47 with:
  - `run_start {'seed':42,'cutoff':-0.5}`
  - `data_loaded {'n_rows':291,'n_participants':149,'myopia_m050':190,'normal_m050':101}`
  - `outer_start {'task':'reg','outer_fold':1,'n_tr':233,'n_te':58}`
- **Stderr:** only TF oneDNN informational lines; no Python traceback.
- **Artifacts:** no predictions/checkpoints written in `results/phase3_run1/`.
- **GPU snapshot after exit:** RTX 4060 idle (8% util, 1083/8188 MiB) ? no active training load.

## 2) Root Cause Findings

### Confirmed code bug (high confidence)
- **UV2 candidate `uv2_run_uv2_selected` was misconfigured in `src/phase3_run1_train.py`.**
- `uv2_fixed_candidates()` set `extra_cols='RAW_V2'` sentinel. `fit_predict_one` resolved raw column list for `Xtr_h/Xte_h`, but passed `cand` with unresolved `extra_cols='RAW_V2'` into `HybridUV2(...)`.
- `HybridUV2`/`build_v2_features` interpreted `'RAW_V2'` as iterable characters and generated invalid columns `['R','A','W','_','V','2','ff_R',...]`, causing `KeyError: ... not in index`.
- **Reproduced in debug run:** `debug_stdout.log` shows all 5 inner folds for `uv2_run_uv2_selected` failed with this exact KeyError; `uv2_candidate_done score=nan`.

### Contributing observability gaps (high confidence)
- Original script had insufficient logging around inner folds/candidate evaluations and no live flush/checkpoint file during selection.
- Exceptions in inner fold were caught and recorded only in memory; if process died before final artifact save, evidence was lost.
- Original process likely exited before emitting traceback to stderr (possible unhandled exception in non-logged path, native crash, or external termination); evidence insufficient to prove native/CUDA crash. No OOM/CUDA error in logs.

### Secondary bug found during debug (fixed)
- `save_artifacts` crashed with `KeyError: 'model'` when participant-level table/paired comparison handling assumed non-empty columns. Fixed by empty/column guards and by avoiding `Path` variable shadowing.

## 3) Diagnostic Runs (Limited, reg outer fold 1 only)

### Run A: `diag_reg_fold1` (exit 1)
- Command: `python -u src/phase3_run1_train.py --tasks reg --outer-folds 1 --debug --out-dir results/phase3_run1/debug/diag_reg_fold1`
- Result: UV2 v3default completed 5 inner folds; UV2 run_uv2_selected failed 5/5 with RAW_V2 KeyError; selected v3default; all 7 models completed outer-test predictions; **failed in save_artifacts** with `KeyError:'model'`.
- Evidence: `debug_stdout.log`, `debug_stderr.log`, `exit_code.txt`.

### Run B: `diag_reg_fold1_fix` (exit 1)
- After fixing RAW_V2 resolution into `HybridUV2` candidate; run_uv2_selected inner folds succeeded and selected (score 0.6205 vs 0.6494 MAE for v3default). All 7 models completed.
- Still failed in `save_artifacts` KeyError due `pt`/Path handling bug.
- Evidence: `debug_stdout_fix.log`, `debug_stderr_fix.log`.

### Run C: `diag_reg_fold1_fix2` (terminated by tool timeout, not model failure)
- After save_artifacts guard fix. Completed UV2 selection, Baseline/LR/RF/XGB/MLP/UV1 outer-test fits; last log line `UV1 model_done sec=6.77`.
- Process was terminated by the 120s shell tool timeout while UV2 outer fit/save was still running; no exit code file written. **Not a training failure**.
- Evidence: `debug_stdout_fix2.log`, `debug_stderr_fix2.log` (no traceback), live logs in `diag_reg_fold1_fix2/logs/`.

## 4) Fixes Applied (safe, no architecture changes)
- Added `faulthandler`, line-buffered stdout, live `run_live.log` and `gpu_events_live.json`.
- Added inner-fold start/done/error logging with timestamps and traceback tails.
- Added `--tasks`, `--outer-folds`, `--debug`, `--out-dir` for limited diagnostic runs.
- Fixed UV2 `extra_cols='RAW_V2'` sentinel resolution before passing to `HybridUV2`.
- Added GPU patch for UV2 XGBoost/CatBoost (`device=cuda, tree_method=hist` / `task_type=GPU`) preserving hparams/architecture.
- Fixed `save_artifacts` empty/column guards and variable shadowing.
- Added checkpoint writes after outer fold completion (existing code path) and live logs.

## 5) Workload Estimate (from diagnostic reg fold 1)
- UV2 inner CV (2 candidates x 5 folds): ~99s (fix2 run; GPU active).
- Outer-test model fits: Baseline/LR/RF/XGB/MLP/UV1 ~22s observed; UV2 expected ~4-8s; total per outer fold ~2-3 min.
- Full run estimate: 5 outer folds x 2 tasks x ~3 min = **~30 min** (rough, depends on GPU contention/CPU MLP). UV2 selection dominates.

## 6. Safe Restart Recommendation
- **Do not restart full run yet.** Run a single short confirmation: complete reg outer fold 1 with fixed script to ensure UV2 outer fit + artifact save completes, then get approval for full 5x2 nested CV.
- Keep frozen config: -0.50D cutoff, same folds, same UV2 candidate set, no unregistered hyperparams, GPU XGBoost/CatBoost, MLP/RF/LR CPU.
- Preserve all existing files; write new outputs under versioned/debug dirs.

## 7. Files Preserved
- Original raw/processed datasets, existing models, Phase 2/2.1 reports, and prior `results/phase3_run1/logs/stdout.log`/`stderr.log` untouched.
