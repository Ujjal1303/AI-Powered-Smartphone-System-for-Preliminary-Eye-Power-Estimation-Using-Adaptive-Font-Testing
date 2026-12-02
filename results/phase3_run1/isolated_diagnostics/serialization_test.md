# Serialization / Reopen Test

Generated: 2026-11-28T02:25:42

## Scope
Isolated fold-1 UV1/UV2 model and prediction serialization/reopen checks. New diagnostic filenames only.

## Results
| Artifact | Save | Size | Reopen | Max abs pred diff | Verdict |
|---|---|---:|---|---:|---|
| `uv1_fold1_model.joblib` | PASS | 21,304,000 | PASS | 8.881784197001252e-16 | PASS |
| `uv1_fold1_predictions.csv` | PASS | 2,090 | PASS (readable) | n/a | PASS |
| `uv2_fold1_model.joblib` | PASS | 8,075,669 | PASS | 8.881784197001252e-16 | PASS |
| `uv2_fold1_predictions.csv` | PASS | 2,092 | PASS (readable) | n/a | PASS |

## Notes
- Reopen comparison used same test features and same prediction column selection (`sphere_pred`).
- Differences are floating-point noise.
- This test does not cover integrated pipeline checkpoint manifest/final artifact bundle; that is validated in confirmation_reg_fold1_v2.
