# Confirmation Report - reg outer fold 1

## Result: **FAIL**

## Configuration (as run)
- Task: reg, outer fold 1 only
- Data: 291 rows / 149 participants / myopia_m050=190, normal_m050=101
- Split: n_tr=233, n_te=58 (from stdout)
- Seed 42, cutoff -0.50, frozen UV2 candidates, Phase 2 fold/schema
- Command: `python -u src/phase3_run1_train.py --tasks reg --outer-folds 1 --debug --out-dir results/phase3_run1/confirmation_reg_fold1`
- Foreground with redirected logs; no 120s timeout imposed by this command invocation itself, but run did not reach completion.

## Observed Progress (stdout evidence)
- Completed inner CV for both UV2 candidates (5 folds each):
  - `uv2_v3default` score 0.6494414078684593
  - `uv2_run_uv2_selected` score 0.6205304446166934
- `uv2_selected`: `uv2_run_uv2_selected`
- Outer model fits completed/logged: Baseline_mean 0.0s, Linear_Regression 0.0s, Random_Forest 0.2s, XGBoost 0.41s gpu=True, MLP 9.26s cpu.
- **Missing from stdout:** UV1 model_done, UV2 model_done, save_artifacts/checkpoint/prediction/metric writes, final status.

## Artifacts
- Present: `stdout.log` (8144B), `stderr.log` (2586B, TF oneDNN/cpu_feature_guard only, no traceback), `logs/run_live.log`, `logs/gpu_events_live.json`, `checkpoint_manifest.json` (this FAIL manifest).
- **Missing required outputs:** `fold1_predictions.csv`, `fold1_metrics.json`, `selected_uv2_config.json`, complete checkpoint/prediction artifacts. No outer-test predictions saved; nothing to reopen/verify.

## Process/Environment Evidence
- `exit_code.txt`: MISSING
- Python process not running after stall; `nvidia-smi` shows GPU idle (33% util transient / ~1068 MiB, no training load). No Python traceback in stderr.

## Conclusion
Confirmation **FAILS** acceptance criteria: UV1/UV2 outer-fit completion not confirmed, save_artifacts not executed, predictions/metrics/selected config/checkpoints not produced or reopen-verified. Failure occurs after MLP and before UV1 completion log?likely silent/native crash or hang in UV1/UV2 outer fit or post-MLP path; root cause unresolved. 

## Restrictions Honored
- No full Phase 3 training started. No other outer folds run. No frozen candidates/hyperparams changed. No previous diagnostic outputs overwritten. No existing trained models modified. Original datasets/reports preserved.
