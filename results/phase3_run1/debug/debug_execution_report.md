# Debug Execution Report

## Commands Run (limited diagnostics only)
1. `python -u src/phase3_run1_train.py --tasks reg --outer-folds 1 --debug --out-dir results/phase3_run1/debug/diag_reg_fold1` (exit 1)
2. `python -u src/phase3_run1_train.py --tasks reg --outer-folds 1 --debug --out-dir results/phase3_run1/debug/diag_reg_fold1_fix` (exit 1)
3. `python -u src/phase3_run1_train.py --tasks reg --outer-folds 1 --debug --out-dir results/phase3_run1/debug/diag_reg_fold1_fix2` (terminated by 120s shell tool timeout; not a model error)

## Key Results
- **Original failure cause (confirmed):** UV2 `extra_cols='RAW_V2'` sentinel passed unresolved into HybridUV2, causing `KeyError` on characters `R,A,W,_,V,2`.
- **Fix validated:** run_uv2_selected candidate completed all 5 inner folds after fix (MAE 0.6205) and was selected over v3default (0.6494).
- **GPU:** XGBoost logged `gpu=True`; UV2 patched for GPU-capable learners; RTX 4060 previously observed active. MLP CPU by config.
- **Artifacts:** debug logs and live logs created under `results/phase3_run1/debug/`; no full-run artifacts generated.

## Remaining Risk Before Full Restart
- Run C did not complete final artifact save due tool timeout; need one clean completion of reg outer fold 1 with sufficient timeout to confirm checkpoint/save path.

## Recommendation
Do not auto-restart full Phase 3. After approval, run: single-fold confirmation (reg fold 1), verify outputs/checkpoints, then full nested CV run with unbuffered logging and periodic checkpoints.
