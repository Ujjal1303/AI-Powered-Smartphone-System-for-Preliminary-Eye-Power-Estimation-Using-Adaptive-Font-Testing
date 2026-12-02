# Changelog

## [2026-11-11] Fix: per-eye sphere bug + UV Model + myopia-only rename

### The sphere bug

`src/load_real_data.py` overwrote the per-eye `sphere` column (written by
`build_real_dataset.py`) with `sphere_od`, so the left eye received the right
eye's target on every row where the two differ — 115 rows in the raw data.
The loader now keeps an existing per-eye `sphere` and only falls back to
`sphere_od`/`sphere_os` when no `sphere` column exists.

Effect: label counts 208/92 → **206/94** (myopia/normal) on the 300-row
processed file; 197/94 on the 291-row modeling set.

### What changed

**File:** `src/load_real_data.py` — keep per-eye `sphere` (see above)

**File:** `src/uv_model.py` (new) — the UV hybrid model:
- Level 0: three views (near / far / full+gaps) × three learners
  (Ridge / ExtraTrees / XGBoost) → 9 out-of-fold sphere estimates
- Level 1: non-negative linear fusion of the 9 experts (context gate
  implemented but off by default — it overfit at ~230 rows)
- Level 2: sphere estimate, myopia logistic head, 90% split-conformal
  interval, referral flag (near-threshold probability, wide interval, or
  top-decile expert disagreement)
- All folds are group-aware (`GroupKFold` / `GroupShuffleSplit` on
  `participant_id`) so both eyes of a participant never straddle a split

**File:** `requirements.txt` — added `xgboost==3.2.0`

**File:** `src/visualise_results.py` — figure title
`Hyperopia Sphere Estimation` → `Myopia Sphere Estimation`

**Renames:** README, `docs/METRICS.md`, `docs/ACCURACY_IMPROVEMENT_REPORT.md`,
`todo.txt`, `data_collection_form.md` — "VisionScreen Hyperopia" →
"VisionScreen Myopia". Scope statement added: this version screens for
myopia only; hyperopia needs data collection and is future work.

### Regenerated results (all after the fix)

Baseline (`real_only`, N=59): XGBoost MAE 0.258 / R² 0.794; RF 0.275 / 0.818;
NN 0.432 / 0.757; best calibrated XGB accuracy 98.3% (threshold 0.490);
90% interval coverage 96.6%, referral 23.7%.

UV (grouped, 5 repeats, held-out participants): UV MAE 0.293 / R² 0.848 /
Acc 0.953 / AUC 0.976; RF 0.235; XGBoost 0.238; Ridge 0.645. UV 90%
interval coverage 94.2%, referral rate 17.8%. Row-level XGBoost MAE 0.252
vs 0.238 grouped — no obvious row-level leakage.

UV trades ~0.055 D of MAE for calibrated intervals and a referral rule; it
is reported **alongside** XGBoost, not as a replacement.

---

## [2026-06-01] Fix: TFLite conversion — concrete function approach

### What went wrong (full history)

Three consecutive attempts to convert the Keras model to TFLite all failed:

**Attempt 1:** Direct `from_keras_model()` with Keras 3.x (default)
```
loc(fused["ReadVariableOp:"]): error: missing attribute 'value'
LLVM ERROR: Failed to infer result type(s).
Aborted (core dumped)
```

**Attempt 2:** `TF_USE_LEGACY_KERAS=1` to load via tf-keras (Keras 2.x)
```
WARNING: ... you do not have the tf_keras package installed
ImportError: Keras cannot be imported.
```

**Attempt 3:** Installed `tf-keras==2.16.0`, tried loading `.h5` file via tf-keras
```
TypeError: Unrecognized keyword arguments: ['batch_shape', 'optional']
```

### Root cause

TF 2.16.1 has a **bidirectional incompatibility** between Keras 2.x and 3.x:

| Path | Failure |
|---|---|
| Keras 3.x → TFLite `from_keras_model()` | MLIR crash: `ReadVariableOp` missing `.value` attribute |
| Keras 3.x `.keras` → tf-keras `load_model()` | Deserialization crash: `batch_shape`, `optional` unrecognized |
| Keras 3.x `.h5` → tf-keras `load_model()` | Same deserialization crash (Keras 3.x writes its own schema into HDF5) |

Keras 3.x changed both its variable storage format (breaking MLIR TFLite converter) and its serialization schema (breaking Keras 2.x deserialization). No file format bridges this gap.

### What changed

**File:** `src/convert_tflite.py` — rewritten conversion pipeline

1. Load `.keras` model with **Keras 3.x** (native `import keras`, unaffected by env var)
2. Extract all weights as **numpy arrays** (`w.numpy()` on each tensor) — format-agnostic
3. Rebuild identical architecture in **tf-keras** (Keras 2.x, via `TF_USE_LEGACY_KERAS=1`)
4. Load numpy weights via `model.set_weights(weights)` — no serialization involved
5. Convert using **`from_concrete_functions()`** instead of `from_keras_model()` — traces a raw TF function, bypassing Keras serialization entirely

**File:** `src/train_models.py` — removed `.h5` save (no longer needed)

**File:** `requirements.txt` — added `tf-keras==2.16.0`

### Why concrete function conversion works

`from_concrete_functions()` traces the model's forward pass as a concrete TF function with fixed input signatures. This produces a clean TF graph without Keras-specific variable ops. The MLIR converter then processes standard TF ops (`MatMul`, `BiasAdd`, `Relu`, `Dropout`) which it handles correctly. The Keras 3.x `ReadVariableOp` issue never appears because the graph is constructed at the TF level, not the Keras level.

### Verification

1. `python src/train_models.py` — NN trains, saves `models/nn_hyperopia.keras`
2. `python src/convert_tflite.py` — conversion succeeds, produces `models/hyperopia_model.tflite`
3. Benchmark outputs model size, mean latency, and 95th percentile latency for Table 7

---

## [2026-06-01] Fix: TFLite benchmark — scaled input + microsecond precision

### What went wrong

Two issues with the TFLite benchmark output:

1. **TFLite output was `123.66 D`** (should be 0–5 D). The test input used raw feature values (e.g., `near_accuracy=0.38`, `age=35`) but the model was trained on StandardScaler'd data. Unscaled input produces meaningless predictions.

2. **Latency showed `0.00 ms`** for all metrics. The quantized model (14.5 KB, 0.023M ops) completes inference in ~10 μs. Formatting with `:.2f` ms rounds sub-millisecond values to zero.

### What changed

**File:** `src/convert_tflite.py`, benchmark section

1. Added `import joblib` and loaded `models/scaler.pkl` (the StandardScaler fit during training)
2. Test input is now scaled: `scaler.transform(test_input_raw).astype(np.float32)`
3. Increased warm-up from 5 to 50 iterations, benchmark from 100 to 1000 iterations for stable timing
4. Latency now reported in **microseconds** (μs) instead of milliseconds (ms)
5. Target threshold displayed as `< 50,000 μs (50 ms)` for clarity
