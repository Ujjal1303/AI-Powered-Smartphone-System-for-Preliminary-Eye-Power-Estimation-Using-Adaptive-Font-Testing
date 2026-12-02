# Deployment Decision Report

## Decision
**CONDITIONAL GO for controlled research integration planning**. **NO-GO for clinical deployment**.

## Findings
- RF cls: 5/5 fold artifacts uniform, compatible, 23/23 inference tests pass — safest ensemble candidate.
- UV2 reg/cls: artifacts load/predict and same interface, but **selected configs differ across folds** (heterogeneous). Ensemble mean is mechanically possible but must be disclosed; single refit would be cleaner but requires separate approved training.

## Required before integration
1. Choose and document RF ensemble as cls primary; decide UV2 reg strategy (heterogeneous ensemble disclosed vs. approved refit).
2. Implement Flask backend with strict input validation/range checks.
3. Feature derivation from raw app measurements to frozen FEATURE_COLS.
4. Per-eye structured payload with participant_id/eye; fellow-eye fallback warning.
5. Execute PV validation plan on implemented endpoint.
6. Security/privacy review.

No HTML integration performed. Await approval.
