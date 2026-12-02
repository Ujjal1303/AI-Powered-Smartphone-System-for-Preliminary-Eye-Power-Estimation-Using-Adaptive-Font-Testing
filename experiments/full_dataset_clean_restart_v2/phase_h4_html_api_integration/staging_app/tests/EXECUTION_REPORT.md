# VisionScreen Integration Execution Report

## Scope
Integrated app created at `integrated_app/` using `templates/test_page_v3.html` as canonical frontend. Original template backed up to `integrated_app/backup/test_page_v3_original.html`. No trained models retrained/modified; deployment artifacts copied read-only under `integrated_app/models/`.

## Components
- Backend: `app.py`, `inference_service.py`, `model_loader.py`, `app_feature_engineering.py`, `validation.py`
- Frontend: `templates/index.html` (preserved workflow/design; added ID/Age/Eye, Predict, results modal)
- Models: 5-fold UV2 reg, 5-fold RF cls primary, 5-fold UV2 cls secondary, plus copied UV1 artifacts

## Critical fix applied
UV2 RAW_V2 folds require raw per-size `near/far rt/correct/blur` columns. Fixed by passing through original raw measurements in `app_feature_engineering.py` and carrying them in inference df; no fabricated values. UV2 fellow-eye uses same-participant same-request data only; missing fellow handled by model NaN/train-median behavior with warning.

## Service-level tests (PASS 10/10)
```json
[
  {
    "test": "health",
    "status": "PASS",
    "detail": {
      "models": [
        "reg_uv2",
        "cls_rf",
        "cls_uv2"
      ]
    }
  },
  {
    "test": "both_eye_prediction",
    "status": "PASS",
    "detail": {
      "n_eyes": 2,
      "eyes": [
        "left",
        "right"
      ]
    }
  },
  {
    "test": "right_eye_only",
    "status": "PASS",
    "detail": {
      "warnings": [
        "Single-eye input: UV2 fellow-eye features will use missing-fellow handling (train median) inside model; confidence may be reduced."
      ]
    }
  },
  {
    "test": "left_eye_only",
    "status": "PASS",
    "detail": {
      "warnings": [
        "Single-eye input: UV2 fellow-eye features will use missing-fellow handling (train median) inside model; confidence may be reduced."
      ]
    }
  },
  {
    "test": "missing_raw_feature",
    "status": "PASS",
    "detail": "Missing field near_rt_8mm for eye right."
  },
  {
    "test": "invalid_input_age",
    "status": "PASS",
    "detail": "age must be between 5 and 120."
  },
  {
    "test": "repeatability",
    "status": "PASS",
    "detail": {
      "same": true
    }
  },
  {
    "test": "fresh_artifact_reload",
    "status": "PASS",
    "detail": {
      "same": true
    }
  },
  {
    "test": "uv2_heterogeneity_disclosed",
    "status": "PASS",
    "detail": {
      "disclosed": true
    }
  },
  {
    "test": "single_eye_fellow_warning",
    "status": "PASS",
    "detail": [
      "Single-eye input: UV2 fellow-eye features will use missing-fellow handling (train median) inside model; confidence may be reduced."
    ]
  }
]
```

## Flask API tests
Flask not installed in current `.venv` (`ModuleNotFoundError: flask`); API endpoints implemented (`GET /`, `GET /api/health`, `POST /api/predict`) but runtime API smoke via Flask server not executed in this environment. Service-level equivalents for validation/prediction passed.

## Remaining limitations
- Flask dependency missing in `.venv`; install `integrated_app/requirements.txt` before running server.
- UV2 ensembles heterogeneous (inner-CV fold configs differ) — disclosed in UI/report.
- Single-eye inference uses model missing-fellow behavior; confidence reduced.
- Research-only; no clinical validation; cutoff -0.50 D.
