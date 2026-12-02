# API Response Compatibility Report (Phase H3)

## Scope
Staging-only adapter structure assessment. No public server started. No HTML v3 modified.

## Phase D adapters
- **UV1/RF/Ridge/XGB/LogReg (successful cases)**: Adapter `format_response` emits required keys `ok, cutoff_d, n_eyes, warnings, disclaimer, results`; regression includes `sphere_d_mean`, `sphere_d_std`, `confidence_interval_d`, `regression`; classification includes `classification` with `p_myopia_mean/std, label_by_probability, label_by_sphere_cutoff, cutoff_d, threshold`.
- **No fabricated CI/std**: `confidence_interval_d` null; std null for single-artifact predictions; warnings included.
- **Cutoff preserved**: `cutoff_d=-0.50`.
- **UV2**: schema/load validated, but actual `predict_full` inference failed in H3 due runtime contract mismatch (`KeyError: participant_id` inside `uv_model_v2.build_v2_features` / `predict_full` path) for all evaluated UV2 fold cases. Not API-compatible in current staging runtime until fixed.

## Phase 3
- Existing Phase 3 InferenceService contract unchanged; Phase3EnsembleAdapter construct smoke passed in H2/H3. Full Phase 3 fold OOF rerun through staging adapter was not executed in H3 due runtime/weight; comparison uses preserved Phase D/PRIMARY comparison artifacts and clearly marks this limitation.

## Compatibility decision
- **Technically compatible for isolated staging schema/response**: Phase D UV1, RF, Ridge, XGB, LogReg (with caveats).
- **Not compatible yet**: Phase D UV2 (runtime failure).
