# GPU Environment Audit ? VisionScreen

**Date:** 2026-11-28  
**Scope:** Audit only. No packages/drivers/CUDA changed, no training started, no existing files overwritten.

## 1. NVIDIA GPU Detection (nvidia-smi)
- GPU: **NVIDIA GeForce RTX 4060 Laptop/desktop WDDM** (name reported as GeForce RTX 4060)
- Driver: **616.92** (NVML) / Windows driver **32.0.16.1692**
- CUDA UMD/Driver API reported by nvidia-smi: **13.4** (KMD 616.92, CUDA UMD 13.4)
- VRAM: **8188 MiB**
- Display: On; WDDM; no ECC
- Status: GPU visible and active.

## 2. NVIDIA Driver / CUDA Compatibility
- Windows video controller: NVIDIA GeForce RTX 4060, DriverVersion 32.0.16.1692.
- `nvcuda.dll` present: `C:\Windows\System32\nvcuda.dll`.
- CUDA Toolkit: **not installed** (no `nvcc`, no `CUDA_PATH/CUDA_HOME`, no `C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA`).
- Interpretation: Driver is installed and recent; CUDA toolkit is not installed system-wide. Some Python wheels (XGBoost/CatBoost) may bundle/use runtime components; TensorFlow Windows native GPU support is separate from driver presence.

## 3. TensorFlow 2.16.1 GPU Availability
- Current env: `.venv\Scripts\python.exe`, **Python 3.10.11**, Windows-10-10.0.26200.
- TensorFlow: **2.16.1**
- `tf.test.is_built_with_cuda()`: **False**
- `tf.config.list_physical_devices('GPU')`: **[]**
- Build info: `is_cuda_build=False`, `is_rocm_build=False`, `is_tensorrt_build=False`
- **Result:** TensorFlow in this env is CPU-only. Native Windows GPU training is not available with this build. Official TF guidance: TF >= 2.11 does not support native Windows GPU; Windows GPU path is via WSL2/Linux or legacy TF 2.10 (not recommended for this project).

## 4. Keras GPU Availability
- Keras: **3.12.4**
- Backend in current env follows TensorFlow CPU build; no GPU devices exposed.
- **Result:** Keras GPU unavailable in current env.

## 5. XGBoost GPU Support
- XGBoost: **3.2.0**
- Quick smoke tests (random 200x10 data): 
  - `{'tree_method':'hist','device':'cuda'}`: **ok**
  - `{'tree_method':'hist','device':'cuda:0'}`: **ok**
  - sklearn `XGBClassifier(tree_method='hist', device='cuda')`: **ok**
  - `tree_method='gpu_hist'`: invalid in XGBoost 3.x (expected; use `device='cuda', tree_method='hist'`).
- **Result:** XGBoost GPU appears functional on this machine for basic training. Must be validated on real project data/folds before enabling in production runs.

## 6. CatBoost GPU Support
- CatBoost: **1.2.10**
- Quick smoke tests: `CatBoostClassifier(task_type='GPU', devices='0')` **ok**; `CatBoostRegressor(task_type='GPU', devices='0')` **ok**.
- **Result:** CatBoost GPU appears functional. Validate on real workload; for small 291-row dataset GPU overhead may outweigh benefit.

## 7. Environment: Native Windows or WSL2
- OS: **Native Windows** (Windows-10-10.0.26200).
- WSL: **not installed** (`wsl --status` reports WSL not installed).
- PowerShell invoked as Windows shell.

## 8. Best Compatible GPU Configuration
| Component | Best safe option now | GPU-ready option (future) |
|---|---|---|
| UV1/UV2 orchestration | CPU | CPU (orchestration) |
| UV2 XGBoost/CatBoost learners | CPU default; optional GPU after real-data benchmark | `device=cuda, tree_method=hist` / `task_type=GPU` |
| Random Forest | CPU | CPU |
| Linear/Logistic Regression | CPU | CPU |
| MLP (TF/Keras) | CPU in current env (small data, feasible) | WSL2 + Linux TF GPU env (official) |
| XGBoost standalone | CPU default, GPU optional | `device=cuda` validated per run |
| CatBoost standalone | CPU default, GPU optional | `task_type=GPU` validated per run |

## Risks / Cautions
- Do not assume XGBoost/CatBoost GPU quick tests equal full-pipeline readiness; check memory, determinism, and fold-level behavior.
- Small dataset (149 participants/291 eyes) may run slower on GPU due overhead.
- TF GPU on native Windows is not supported by current TF 2.16.x official path; WSL2 is the supported route.
- No installs/driver/CUDA changes made.
