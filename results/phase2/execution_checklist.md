# Phase 2 Execution Checklist (Do Not Execute Without Approval)

## A. Freeze / Governance
- [x] Lock clinical cutoff: `MYOPIA_CUTOFF = -0.50 D`.
- [x] Lock regression target: `sphere`.
- [x] Lock classification target: `label_m050` (Myopia vs Normal).
- [x] Lock dataset: `MAX_VALID_INDEPENDENT` only for primary training.
- [x] Preserve PRIMARY/SENSITIVITY/SENS_B for comparison only.
- [x] Preserve raw CSV/Excel, processed datasets, models, reports, figures.

## B. Data / Leakage
- [x] Exclude quarantined/conflicting/ambiguous/uncertain records per A+C.
- [x] Participant-level grouping (`participant_id`).
- [x] Both eyes same fold.
- [x] No overlapping old holdout used as independent validation.
- [ ] Create/register independent prospective external cohort (required before final validation claim).

## C. Protocol
- [x] Nested participant-level CV specified (outer 5, inner 5, StratifiedGroupKFold, seed 42).
- [x] Preprocessing fit on train partition only.
- [x] Feature selection/tuning confined to inner CV (if executed).
- [x] UV2 fellow-eye features same-split only, no fellow label/sphere leakage.
- [x] Metrics and bootstrap CI specified.

## D. Model Fairness
- [x] UV1/UV2 architecture preserved.
- [x] Same cutoff/folds/targets/preprocessing/metrics for all models.
- [x] Paired participant-level UV1 vs UV2 comparison planned.
- [ ] Pre-register UV2 config policy (v3 default vs run_uv2 selected vs inner-CV selected) before training.
- [ ] Confirm MLP TF/Keras environment compatibility in execution env.

## E. Scripts / Artifacts (prepared, not run)
- [x] `results/phase2/protocol_freeze.md`
- [x] `results/phase2/training_config.yaml`
- [x] `results/phase2/evaluation_protocol.md`
- [x] `results/phase2/fold_assignment.csv`
- [x] `results/phase2/feature_schema.xlsx`
- [x] `results/phase2/data_readiness_report.md`
- [x] `results/phase2/execution_checklist.md`
- [ ] Training script implementation (only after approval) ? save under `src/phase2_*.py` or `scripts/`, no overwrite existing scripts.
- [ ] Dry-run validation script (schema/fold/leakage checks) ? execute only after approval.

## F. Execution Gate
- [ ] **Explicit user approval received to start training.**
- [ ] Confirm no file overwrite targets.
- [ ] Confirm output version directory for new models/reports.
