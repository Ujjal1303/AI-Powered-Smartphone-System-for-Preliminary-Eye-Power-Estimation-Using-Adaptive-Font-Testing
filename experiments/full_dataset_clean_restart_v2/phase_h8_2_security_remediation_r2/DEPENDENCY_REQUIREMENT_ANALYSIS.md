# Dependency Requirement Analysis (H8.2-R2)

## Scope
Phase 3, Phase D UV1/UV2, H3.2 UV2 adapter, H8 staging HTML/API inference paths.

## Evidence
- `integrated_app/models/artifacts/` contains joblib RF/UV1/UV2 fold artifacts only (no `.keras`/`.h5`).
- `integrated_app/inference_service.py` and `model_loader.py` load joblib artifacts via `joblib.load`; no TensorFlow/Keras imports.
- `integrated_app/models/source/phase3_full_run1.py` contains TensorFlow/Keras imports only inside MLP-specific code paths (indented), not top-level; MLP artifacts (`*.keras`) exist in `results/phase3_full_run1/models` but are not selected/deployed in integrated app artifacts.
- Phase D clean-restart models: `experiments/full_dataset_clean_restart_v2/models` contains 60 `.joblib` files; no TF/Keras artifacts.
- H3.2 adapter (`phaseD_uv2_adapter_h3_2.py`) uses numpy/pandas/joblib/sklearn-compatible runtime; no TF.
- H8 staging app imports: flask, werkzeug, numpy, pandas, sklearn/scipy/joblib/xgboost/catboost, waitress/security modules.

## Conclusion
- **TensorFlow/Keras: NOT REQUIRED** for selected Phase 3 RF/UV1/UV2, Phase D UV1/UV2, H3.2 adapter, and H8 staging HTML/API inference.
- **TensorFlow/Keras REQUIRED only if** MLP `.keras` artifacts are selected/loaded (not in scope/selected).
- R2 proceeds **without TensorFlow/Keras Group 4** per user approval.
