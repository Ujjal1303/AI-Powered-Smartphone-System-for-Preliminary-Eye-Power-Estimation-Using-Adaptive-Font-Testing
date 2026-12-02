# MLP Compatibility Report (Phase 2.1 Preflight)

## Environment (verified)
- Python: 3.11.9 (venv `.venv`)
- TensorFlow: 2.16.1
- Keras: 3.12.4
- scikit-learn: 1.4.2, XGBoost: 3.2.0, CatBoost: 1.2.10
- CPU: available (`/physical_device:CPU:0`)
- GPU: none detected (`[]`)

## Existing MLP (from `src/train_models_v3.py`)
- Architecture: `Input -> Dense(64,relu) -> Dropout(0.2) -> Dense(32,relu) -> Dense(1)`
- Regression: linear output, `Adam(1e-3)`, loss `huber`, metric `mae`
- Classification: sigmoid output, `Adam(1e-3)`, loss `binary_crossentropy`, metric `accuracy`, balanced sample weights
- Training: `EarlyStopping(val_loss, patience=10, restore_best_weights=True)`, epochs 100, batch 32, grouped 20% validation carve-out when >=5 groups else validation_split=0.2
- Random seed: `tf.keras.utils.set_random_seed(SEED)` (SEED=42)

## Input/Preprocessing Compatibility
- Expected input dim: 11 baseline `FEATURE_COLS` (canonical v3): near/far min_font, accuracy, response_time, latency_slope, far_latency_slope, age, cs_factor, A_max.
- Eye-level dataset requires rename/derivation to canonical names (`*_mm/*_ms` rename, compute latency slopes, A_max, cs_factor) - same as v3 `load_data`.
- Preprocessing: train-only impute/clip/scale via `fit_transforms`; MLP must receive transformed/scaled features.

## Dry-Run Checks (no fit)
- TensorFlow/Keras import: OK
- Model build/compile with input_dim=11: OK
- No GPU: acceptable for small tabular model; CPU-only training expected slower but feasible.
- Reproducibility: seed setting present in code; full determinism on CPU/GPU varies by TF ops - document seed and environment, report variance if needed.

## Compatibility Verdict
**GO (conditional)**: MLP is technically compatible with current environment and evaluation protocol, CPU-only.
Conditions: use same nested CV folds; fit preprocessing inside train partition only; keep architecture fixed unless pre-registered; do not include MLP in training until approved.
