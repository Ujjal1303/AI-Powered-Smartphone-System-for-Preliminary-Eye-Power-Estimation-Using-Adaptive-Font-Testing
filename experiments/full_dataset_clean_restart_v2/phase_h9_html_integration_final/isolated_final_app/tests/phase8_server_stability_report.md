# Phase 8 Server Stability Report

- Date: 2026-11-28T05:30:14
- Server: `integrated_app/serve_waitress.py` using Waitress (`waitress==3.0.2`) on `127.0.0.1:5000`, threads=4, model preloaded once per process.
- Existing `integrated_app/app.py` dev entrypoint preserved; Flask app/routes/model logic unchanged.

## HTTP Stability Results
- Total checks: 37/37 PASS

| Group | Name | OK | Status/Error |
|---|---|---:|---|
| health20 | health20#1 | True | 200 |
| health20 | health20#2 | True | 200 |
| health20 | health20#3 | True | 200 |
| health20 | health20#4 | True | 200 |
| health20 | health20#5 | True | 200 |
| health20 | health20#6 | True | 200 |
| health20 | health20#7 | True | 200 |
| health20 | health20#8 | True | 200 |
| health20 | health20#9 | True | 200 |
| health20 | health20#10 | True | 200 |
| health20 | health20#11 | True | 200 |
| health20 | health20#12 | True | 200 |
| health20 | health20#13 | True | 200 |
| health20 | health20#14 | True | 200 |
| health20 | health20#15 | True | 200 |
| health20 | health20#16 | True | 200 |
| health20 | health20#17 | True | 200 |
| health20 | health20#18 | True | 200 |
| health20 | health20#19 | True | 200 |
| health20 | health20#20 | True | 200 |
| predict10 | predict10#1 | True | 200 |
| predict10 | predict10#2 | True | 200 |
| predict10 | predict10#3 | True | 200 |
| predict10 | predict10#4 | True | 200 |
| predict10 | predict10#5 | True | 200 |
| predict10 | predict10#6 | True | 200 |
| predict10 | predict10#7 | True | 200 |
| predict10 | predict10#8 | True | 200 |
| predict10 | predict10#9 | True | 200 |
| predict10 | predict10#10 | True | 200 |
| functional | both | True | 200 |
| functional | right_only | True | 200 |
| functional | left_only | True | 200 |
| functional | invalid_age | True | 400 |
| functional | missing_raw | True | 400 |
| functional | repeatability_same_process | True |  |
| restart | repeatability_after_restart | True |  |

## Required Checks
- 20 consecutive GET /api/health: PASS
- 10 consecutive POST /api/predict (both eyes): PASS
- Both-eye / right-only / left-only: PASS
- Invalid input handling: PASS
- Repeatability same process: PASS
- Repeatability after restart: PASS
- Model loading once per process (instrumented): PASS (LOAD_CALLS=1).
- Connection resets/unexpected termination: none observed in Phase 8 Waitress run.

## Browser (Waitress)
- Prediction workflow + CSV export: PASS
- Console errors: []
- Page errors: []