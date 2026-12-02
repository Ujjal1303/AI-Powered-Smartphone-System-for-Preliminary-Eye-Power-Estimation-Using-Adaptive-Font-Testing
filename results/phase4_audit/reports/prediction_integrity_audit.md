# Prediction Integrity Audit

## Verdict: **PASS**

## OOF prediction checks
- Rows: 4074 (expected 4074)
- Unique eyes: 291; participants: 149
- Duplicates: 0; per eye per model/task max: 1
- Count per model/task: min 291, max 291
- Fold assignment mismatches vs frozen fold file: 0; missing assignment: 0
- Participant split across folds: 0; participant overlap: []
- Sphere target mismatch: 0; cls target mismatch: 0; -0.50D def mismatch: 0
- NaN/Inf: y_true 0/0, y_pred 0/0, sphere_true 0/0
- `y_prob` NaN: reg 1455 (expected; regression has no probability), cls 0
- Forbidden feature names in baseline FEATURE_COLS: []
