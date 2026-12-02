# Backup & Rollback Plan (H7 Draft)

## Scope
Staging/research deployment readiness only. No production deployment authorized.

## Backups
- Preserve verified archives: PreCleanRestart (8717 files) and PostPhaseD_PrePhaseE (67045 files).
- Snapshot `integrated_app/`, `experiments/full_dataset_clean_restart_v2/models/`, manifests, configs, and H2-H7 dirs before any approved deployment action.
- Store SHA-256 manifest for every deployed artifact.

## Rollback
- Default backend remains Phase 3. Any Phase D UV2 enablement must be feature-flagged and reversible.
- Rollback trigger: prediction errors, schema mismatch, security incident, unacceptable clinical/safety feedback, or integrity mismatch.
- Rollback action: switch backend config to `phase3_existing`, restart service, verify `/api/health` and smoke tests.
- Never overwrite Phase 3 artifacts; keep immutable versioned deployment packages.

## Required before production
- Auth/TLS/CORS/CSRF/rate limiting, logging/privacy review, dependency CVE scan, monitored staging, explicit approval.
