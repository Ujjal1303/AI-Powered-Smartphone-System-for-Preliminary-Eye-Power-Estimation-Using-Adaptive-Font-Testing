# Runtime Dependency Report (H3.2)

- Python venv: workspace `.venv`
- Core: numpy, pandas, scikit-learn, joblib, xgboost, catboost (required by HybridUV2 learners), scipy as environment dependency.
- Model runtime: `src/uv_model_v2.py`, `src/uv_model.py`, `src/config.py` loaded read-only for unpickling/prediction.
- PYTHONDONTWRITEBYTECODE=1 set during H3.2 execution.
- No dependency upgrades/installs performed by H3.2.
