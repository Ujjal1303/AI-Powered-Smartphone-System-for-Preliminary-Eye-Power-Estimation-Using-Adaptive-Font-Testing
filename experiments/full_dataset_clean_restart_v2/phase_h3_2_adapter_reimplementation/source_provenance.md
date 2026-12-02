# Source Provenance (H3.2)

- **New implementation**: `model_adapters/phaseD_uv2_adapter_h3_2.py` created independently in H3.2.
- **Behavioral reference**: H3.1 repaired UV2 adapter (`phase_h3_1_prediction_reconciliation/model_adapters/phaseD_uv2_adapter_repaired.py`) and H3 root-cause finding (UV2 runtime requires `participant_id,eye` for `build_v2_features/predict_full`).
- **H2 adapter**: NOT used as implementation base/import; H2 remains preserved as-is (including its current on-disk state; original-byte restoration still unresolved per H3.1-R2).
- **Models**: existing Phase D UV2 fold/final artifacts, read-only; SHA-256 verified against H2 staging manifest.
- **No retraining/serialization/promotion/HTML/API changes.**
