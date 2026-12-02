# Data Leakage Audit

## Verdict: **PASS WITH MINOR ISSUES**

## Checks
- Feature schema: 11 baseline features, forbidden target/diagnosis hits: []
- Participants/eyes: 149/291 (myopia 190, normal 101 @ -0.50D)
- Both eyes same outer fold violations: 0
- Participant overlap across outer train/test: none in folds 1-5
- Preprocessing: train-only impute/±3σ latency clip/scaler in frozen implementation; UV2 fellow-eye lookup within split-permitted df only, no fellow label/sphere/diagnosis.
- Fold assignment matches frozen `results/phase2/fold_assignment.csv`.

## Minor issue (documented, not leakage)
- Exact feature+sphere duplicate rows: 90 rows / 45 participants, all within same participant (left/right eyes identical). Not cross-participant leakage; may reflect measurement/recording duplication but preserved as in MAX_VALID_INDEPENDENT.

## Evidence
- `prediction_audit/data_leakage_audit.json`, `prediction_audit/prediction_integrity_summary.json`
