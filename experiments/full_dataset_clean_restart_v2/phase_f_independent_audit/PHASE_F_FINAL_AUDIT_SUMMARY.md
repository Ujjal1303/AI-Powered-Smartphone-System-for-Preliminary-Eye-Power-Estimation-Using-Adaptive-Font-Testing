# Phase F Final Audit Summary

Generated: 2026-11-29T01:54:35

## Decision: **PASS WITH LIMITATIONS**

## Rationale
- Frozen source checkpoints verified: inv 958, reg 941, cls 933, oof 2900, folds 291, missing 17, PID320 OD unresolved.
- Statistical recalculation rows: 125; mismatches/close flags: 0.
- OOF coverage: 290 rows per model-task (10 model-tasks), 290/291 canonical; PID320 OD absent from OOF.
- Static leakage checks: no participant overlap across folds, no OOF-fold mismatches; preprocessing/fellow-eye boundary not re-executed.
- Figure/table artifact checks: files present; table content recomputation passed for key numeric tables; figure visual proofing remains human-required.
- Integrity: {'checked': 181, 'match': 181, 'modified': 0, 'missing': 0}

## Outstanding issues
- Human visual proofing of 18 figures (PNG/PDF/SVG) not completed.
- PID 320 OD remains unresolved; 290/291 coverage must be disclosed.
- No external clinical validation; 5-fold CV only (n=5); 958 files != 958 independent participants.
- Residual process risk: fold-internal preprocessing/fellow-eye feature boundaries not re-executed in this read-only audit.

## FYDP readiness
- **Conditionally suitable for FYDP inclusion** with required disclosures/limitations and human visual proofing. Not suitable for external clinical validation or disease-diagnosis claims.
