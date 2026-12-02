# Inference Test Report

## Scope
Non-clinical software validation using existing dataset rows as fixtures. No synthetic clinical validation claims.

## Results
All 23 tests PASS (`inference_tests.csv`).
- Both-eye and single-eye prediction: PASS for UV2 reg, RF cls, UV2 cls.
- Missing age (NaN): models/preprocessor produced numeric outputs; **backend must still validate required inputs**.
- Invalid age (-5): numeric outputs returned; **backend must reject out-of-range inputs**.
- Repeat deterministic: max diff 0.
- Reload consistency: max diff 0.
- Cutoff boundary report: recorded; classification label definition remains -0.50 D.
- Fold-ensemble mean: finite outputs and inter-fold std computed.

## Required backend guards
Reject missing/invalid ranges/types before prediction; enforce schema; log warnings for single-eye UV2 fellow-eye fallback.
