# HTML Response Compatibility Report (H4 Staging)

- Staging HTML copy only; original `integrated_app/templates/index.html` unchanged.
- Added staging banner and backend selector (Phase 3 default, Phase D UV2 H3.2 selectable).
- Payload now includes `backend`; existing fields preserved.
- `/api/predict` response preserves required keys: `ok, participant_id, cutoff_d, n_eyes, warnings, disclaimer, results`.
- Per-eye results preserve `sphere_d_mean`, classification with `p_myopia_mean`, labels, cutoff -0.50D.
- UV2 backend: bilateral required; missing fellow-eye causes explicit fallback/reject; no fabricated CI/std/uncertainty.
- Phase 3 fallback remains available.
