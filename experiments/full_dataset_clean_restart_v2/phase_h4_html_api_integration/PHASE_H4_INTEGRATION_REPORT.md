# PHASE H4 — HTML V3 + New Model API Integration (Staging)

Generated: 2026-11-29T04:54:37
Status: COMPLETE

## Protection
- Baseline protected files: 7024. Changed: 0. Missing: 0. No protected files changed: True.
- Original `integrated_app/`, H3.2, Phase D models, Phase 3 artifacts unchanged. All new files inside H4 dir.

## Integration
- Staging app: `staging_app/` (copy of integrated_app) + `h32_adapter/` (copy of H3.2 adapter) + `staging_inference.py` + `staging_model_configuration.json`.
- Backend selection: `phase3_existing` default, `phaseD_uv2_h32` explicit. UV2 bilateral required; missing fellow-eye -> explicit Phase 3 fallback with warning (no fabrication).
- UV2 uses actual H3.2 adapter, 5-fold reg+cls ensemble, exact 31-feature mapping, cutoff -0.50D, no fabricated CI/std/uncertainty.

## Tests
- `api_integration_test_results.csv`: 15 tests, 15 PASS, 0 FAIL.
- Software synthetic fixtures only; not clinical participants.

## Stop
H4 complete only if tests pass and integrity clean. No H5 browser testing started.
