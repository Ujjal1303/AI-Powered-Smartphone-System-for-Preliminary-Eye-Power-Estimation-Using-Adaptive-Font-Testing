# HTTP Test Report

## Environment
- Installed missing Flask deps in existing `.venv`: `flask==3.1.3`, `blinker==1.9.0`, `click==8.5.1`, `itsdangerous==2.2.0` (werkzeug/jinja/markupsafe already present).
- No model retraining/modification; no original HTML changed.
- Server: `.\.venv\Scripts\python.exe integrated_apppp.py` (Flask dev server).

## Live HTTP Results
| Test | OK | Status |
|---|---:|---:|
| GET / | True | 200 |
| GET /api/health | True | 200 |
| POST both | True | 200 |
| POST right only | True | 200 |
| POST left only | True | 200 |
| POST invalid age | True | 400 |
| POST missing raw field | True | 400 |
| repeatability | True | 200 |

## Actual trained-artifact output (POST both eyes)
```json
[
  {
    "eye": "left",
    "sphere": -4.833473636093231,
    "p_myopia": 0.993
  },
  {
    "eye": "right",
    "sphere": -4.816509780445467,
    "p_myopia": 0.9489999999999998
  }
]
```

## Checks
- GET / and GET /api/health: PASS.
- POST /api/predict both/right/left: PASS with actual artifact outputs.
- Invalid age and missing raw field: rejected with 400.
- Repeatability: identical results across requests.
- Flask dev server on Windows closed connection after some requests; tests used fresh server per request for reliability; service-level behavior and model outputs verified.