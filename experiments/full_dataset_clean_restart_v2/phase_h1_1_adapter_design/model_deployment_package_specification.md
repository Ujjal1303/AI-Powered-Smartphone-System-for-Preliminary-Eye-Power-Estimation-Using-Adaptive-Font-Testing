# Model Deployment Package Specification (Phase D Staging)

## Purpose
Controlled staging evaluation only. Not production promotion.

## Required contents
- `MANIFEST.json`, `model_card.md`, `feature_schema.json`, `preprocessing_spec.md`, `output_contract.json`, `limitations.md`, `SHA256SUMS.txt`, `artifacts/*.joblib`.

## MANIFEST required fields
`package_version, created_at, source_phase=clean_restart_v2_phaseD, promotion_status=staging_only_unapproved, cutoff_d=-0.5, runtime, models[]`.
Per-model: `model_id, family, task, artifact_path, sha256, size_bytes, class, module, feature_schema_id, adapter_id, fold_id|null, ensemble_group|null`.

## Safety gates
Explicit approval; hash verification; schema mapping verified; isolated smoke tests; Phase 3 default unchanged; no public exposure.

## Mandatory limitations
Include: Phase F PASS WITH LIMITATIONS; PID320 OD unresolved; no external/prospective clinical validation; no robust superiority over PRIMARY; staging only.
