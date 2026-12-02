# UV2 Root-Cause Analysis (H3.1)

## Symptom
Phase H3: all Phase D UV2 fold reg/cls predictions failed with `KeyError: 'participant_id'` (510 ERROR rows attributed to UV2 KeyErrors + related failures in H3 accounting).

## Root cause
- `uv_model_v2.build_v2_features()` groups by `["participant_id","eye"]` and indexes those columns.
- `HybridUV2.predict_full()` / `_prepare()` call `build_v2_features(X, ...)`.
- H2 `PhaseDUV2Adapter` validated/transformed only the 31 model feature columns and did **not** require or pass `participant_id` and `eye` runtime identifiers.
- When the repaired staging run supplied `participant_id` and `eye`, UV2 predictions succeeded.

## Classification
- **Adapter/runtime contract mismatch** (adapter missing required runtime identifiers), not model weight corruption, not dataset corruption.
- Affects **Phase D UV2** fold models in H3 staging path. Does not affect UV1/sklearn 36-feature pipelines.

## Repair
- Created `PhaseDUV2AdapterRepaired` in H3.1 staging only.
- Requires `participant_id` and `eye` in request; validates them; preserves exact 31-feature schema/order; carries `participant_id,eye` as runtime columns alongside validated 31 features.
- No model artifact changes, no H2 file changes, no retraining.

## Residual risk
- UV2 still requires genuine fellow-eye `ff_*`/`own_minus_ff_*` features; missing/non-finite fellow-eye inputs correctly rejected (no fabrication).
- Any deployment must supply verified participant/eye identifiers and fellow-eye features.
