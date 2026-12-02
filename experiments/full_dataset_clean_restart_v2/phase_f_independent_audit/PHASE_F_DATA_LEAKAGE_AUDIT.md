# Phase F Data Leakage Audit

Generated: 2026-11-29T01:54:35

## Evidence reviewed
- `fold_assignments.csv`, `predictions/oof_prediction_records.csv`, `full_958_file_inventory.csv`, Phase D/CLEAN_RESTART report, protocol/manifests, training population files.

## Findings
- **Fold participant overlap:** 0 PIDs appear in multiple outer folds (from fold_assignments.csv).
- **OOF fold alignment:** 0 mismatches between OOF record fold and fold_assignments for matched pid/eye keys.
- **PID 320 OD in OOF:** absent (0 rows) — consistent with unresolved exclusion.
- **Bilateral/fellow-eye features:** UV2 uses fellow-eye integration by design; this is a *feature* risk only if fellow-eye/target leakage crosses train-test participant boundaries. Fold assignments are participant-keyed in frozen design; no direct participant overlap detected. **POTENTIAL RISK (unverified at code-execution trace level in this read-only audit):** preprocessing/imputation/scaling performed inside fold pipelines vs pre-fold was not fully re-executed; confirm from training code paths if needed.
- **Duplicate/same-measurement groups:** Phase D/V1 diagnostics document identical-measurement and conflict groups; expanded training excludes records touching test PID/measurement-group/hash leakage groups per frozen protocol. This audit confirms no participant fold overlap, but does not re-run training to prove every preprocessing step was fold-internal.

## Classification
- **Confirmed leakage:** None detected by static OOF/fold checks.
- **Potential/unresolved risks:** Fold-internal preprocessing guarantee not re-executed; fellow-eye feature construction should be verified against fold boundaries in code; duplicate/conflict-group provenance remains unresolved (known).

## Recommendation
- Treat as **no confirmed leakage from static fold/OOF checks**, with residual process risk requiring code-level execution trace if making strong clinical claims.
