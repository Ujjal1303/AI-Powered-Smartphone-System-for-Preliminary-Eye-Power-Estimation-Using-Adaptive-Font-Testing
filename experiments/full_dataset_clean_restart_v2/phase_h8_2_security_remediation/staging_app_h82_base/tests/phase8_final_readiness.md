# Phase 8 Final Readiness

- Date: 2026-11-28T05:30:14

## Verdict
- **PASS for controlled local research/demo deployment on Windows with Waitress.**
- Not clinical validation; research screening estimate only.

## PASS
- Waitress installed (`waitress==3.0.2`) and separate entrypoint added: `integrated_app/serve_waitress.py` (127.0.0.1 default, model preloaded once).
- Flask app/dev entrypoint preserved (`integrated_app/app.py` unchanged behavior).
- 20/20 consecutive GET /api/health PASS.
- 10/10 consecutive POST /api/predict PASS (both eyes).
- Right-only and left-only prediction PASS.
- Invalid age/missing raw field rejected with 400.
- Repeatability same process and after restart PASS.
- Model loads once per process (LOAD_CALLS=1).
- No connection resets/unexpected termination observed under Waitress.
- Browser workflow on Waitress: prediction/modal/CSV PASS; console/page errors none.

## FAIL
- None in Phase 8 scope.

## Residual Risks / Controls
- Keep bound to 127.0.0.1 or controlled network; add auth/TLS/logging before broader exposure.
- Model artifacts/cutoff (-0.50D) remain locked; do not retrain/modify.
- Manual human GUI/device acceptance still recommended.
- Do not claim clinical validation.