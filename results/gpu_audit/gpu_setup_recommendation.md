# GPU Setup Recommendation ? VisionScreen

**Audit-only recommendation. No installs/changes performed. Wait for approval before any environment change.**

## Recommendation (Safest Path)

### Phase 3 default (safest, minimal change)
- **Keep current native Windows `.venv` unchanged.**
- **Random Forest, Linear/Logistic Regression, UV1/UV2 CPU orchestration, MLP:** run on **CPU**.
- **XGBoost/CatBoost:** start on **CPU** for baseline reproducibility; optionally enable GPU only after a small real-data benchmark confirms correctness/speed.
- Rationale: dataset is small (291 eyes); CPU is sufficient and avoids environment migration risk.

### Optional GPU acceleration (approved later)
1. **XGBoost (native Windows, current env) ? lowest-risk GPU option**
   - Use `device='cuda', tree_method='hist'` (XGBoost 3.x style). Do not use `gpu_hist`.
   - Quick audit test passed. Before enabling in Phase 3: benchmark one fold on real data, compare CPU vs GPU metrics for equality/tolerance, confirm no memory errors.
2. **CatBoost (native Windows, current env) ? low-risk**
   - Use `task_type='GPU', devices='0'`.
   - Quick audit test passed. Same validation/benchmark required.
3. **TensorFlow/Keras MLP GPU ? requires WSL2/Linux env (recommended official path)**
   - Current TF 2.16.1 Windows build is CPU-only (`is_built_with_cuda=False`, no GPU devices).
   - For GPU MLP, create a **separate WSL2 Ubuntu env** with Linux TF GPU build + compatible NVIDIA driver/CUDA/cuDNN stack; do not alter current Windows env.
   - Given small tabular MLP, GPU gain may be modest; CPU is acceptable.

## Model-by-Model
| Model | Recommended now | GPU feasible | Notes |
|---|---|---:|---|
| UV1 | CPU | Partial | Only XGB/Cat sublearners could use GPU if implemented/configured |
| UV2 | CPU | Partial | XGB/Cat learners GPU-capable; RF/ET/Ridge/meta CPU; preserve architecture |
| Random Forest | CPU | No | sklearn CPU |
| XGBoost | CPU baseline, GPU optional after benchmark | Yes | `device=cuda, tree_method=hist` |
| Linear Regression | CPU | No | sklearn CPU |
| MLP | CPU | Yes in WSL2 TF GPU env | Current Windows TF build CPU-only; WSL2 needed for official GPU path |

## If/When You Approve Changes (not now)
- **No change to current env.** Create new env(s) only.
- For WSL2 TF GPU: install WSL2, Ubuntu, NVIDIA Linux driver integration, compatible CUDA/cuDNN/TensorFlow per official TF Linux GPU table; validate `tf.config.list_physical_devices('GPU')`.
- For XGBoost/CatBoost GPU in current env: no package install needed based on smoke test, but add explicit config flags and benchmark script; keep CPU fallback.
- Record all versions and a reproducibility manifest.

## Final Recommendation
**Use CPU for Phase 3 initial training in the current preserved environment.** Optionally enable XGBoost/CatBoost GPU after approval and a real-data benchmark. Defer TF/Keras GPU unless MLP becomes a bottleneck; if needed, use WSL2 separate env.
