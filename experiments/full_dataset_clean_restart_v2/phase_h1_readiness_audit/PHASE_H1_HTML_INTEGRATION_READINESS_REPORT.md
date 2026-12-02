# PHASE H1 — HTML v3 Integration Readiness Report

Generated: 2026-11-29T02:56:50
Scope: READ-ONLY audit. No model training, no HTML/deployment modification, no public exposure.

## 1) Current HTML v3 Architecture
- **Frontend/UI**: monolithic `integrated_app/templates/index.html`; collects test session, builds payload, calls `POST /api/predict`, renders results.
- **Backend**: `integrated_app/app.py` Flask app; endpoints `/`, `/api/health`, `/api/predict`, `/api/download/<artifact>`.
- **Serving**: `integrated_app/serve_waitress.py` for Waitress; Flask dev server possible via env.
- **Feature engineering**: `integrated_app/app_feature_engineering.py` computes 11 base features + passes raw near/far fields; uses `models/source/feature_engineering.py` slopes.
- **Validation**: `integrated_app/validation.py` enforces participant_id, age 5-50, eye payload, RT/correct ranges, ambiguity rule for 0/1 correct fields.
- **Inference**: `integrated_app/inference_service.py` loads Phase 3 fold ensembles from `models/artifacts/fold{1..5}/{reg,cls}`.
- **Current deployed models**: reg primary UV2, cls primary Random Forest, cls secondary UV2 (Phase 3 nested-CV package, cutoff -0.50D).

## 2) Current Input/Output Contract
### Request (`POST /api/predict`)
```json
{
  "participant_id": "...",
  "age": 0,
  "eyes": {
    "right|left": {
      "near_rt_8mm": ..., "near_correct_8mm": ..., "near_blur_8mm": ...,
      "far_rt_16mm": ..., "far_correct_16mm": ..., "far_blur_16mm": ...
    }
  },
  "correct_format": "letter_counts_0_5|binary_pass_flags_0_1",
  "schema_version": "v2_letter_counts"
}
```
### Response (high level)
- `ok, model_version, deployment_readiness, cutoff_D, regression_unit, n_eyes, results[]`
- per-eye: `sphere_d_mean, sphere_d_std, confidence_interval_d, classification{p_myopia_mean,p_myopia_std,label,threshold,uncertainty_flag}`, `risk_level`, `warnings`

## 3) Phase D Model Artifact Audit (Observed)
| Family | Files | Loadable | Format | Feature schema |
|---|---:|---:|---|---|
| UV1 fold/final reg/cls | 12 | Yes (with src modules) | `uv_model.UVModel` | views near/far/full over 11 base + 4 uv gaps |
| UV2 fold/final reg/cls | 12 | Yes | `uv_model_v2.HybridUV2` | 31 feature cols (base+gaps+fellow-eye ff/own-minus), learners ridge/et/xgb/rf/cat |
| RF fold/final reg/cls | 12 | Yes | sklearn Pipeline(imputer+RF) | 36 `feat__*` feature_names_in_ |
| Ridge fold/final reg/cls | 12 | Not deeply inspected | sklearn-style expected | TBD - inspect before any integration |
| XGB fold/final reg/cls | 12 | Not deeply inspected | sklearn/xgb expected | TBD |

Phase D selection (existing evidence): best reg UV1 MAE 0.8454; best cls RF Acc 0.9070/F1 0.9272/AUC 0.9600. No promotion approved.

## 4) Compatibility Matrix (Summary)
- **Phase 3 deployed artifacts**: COMPATIBLE with current HTML v3 (already integrated).
- **Phase D UV1/UV2**: NOT drop-in compatible. Class names may load, but artifact naming, packaging, loader contract, training protocol, and feature/metadata expectations differ.
- **Phase D RF**: NOT compatible. Direct sklearn Pipeline with 36 `feat__*` columns vs app's wrapper dict + 11 FEATURE_COLS contract.
- **Final Phase D models**: NOT compatible as deployment units without packaging/strategy decision.

## 5) Blocking Gaps
1. **Artifact format/naming mismatch** - loader cannot consume Phase D files without adapter.
2. **Feature schema mismatch** - RF 36 `feat__*` and UV2 31-col/fellow-eye expectations not produced by current pipeline.
3. **No promotion approval** - Phase F PASS WITH LIMITATIONS; PID320 unresolved; no external/prospective clinical validation.
4. **Dependency/runtime uncertainty** - catboost/xgboost/sklearn/joblib version compatibility not pinned for Phase D deployment.
5. **Missing deployment package metadata** - no Phase D MANIFEST/package metadata/contract for app.
6. **Output contract mapping** - current UI expects specific fields/warnings; new models need careful mapping and no overclaiming.

## 6) Recommended Integration Path
**Recommendation: CONTROLLED ADAPTER LAYER, NO DROP-IN REPLACEMENT.**
1. Get explicit promotion approval for specific Phase D model(s).
2. Build Phase D deployment package (manifest, schema, preprocessing spec, model card, cutoff/limitations).
3. Add model-adapter interface in `InferenceService` with config-driven backend selection and Phase 3 fallback.
4. Implement per-model feature adapters with strict schema assertions and deterministic tests.
5. Run isolated smoke/integration tests; no public exposure; keep rollback path.

## 7) Minimal Safe Next Implementation Step
If approved: create a **read-only design+scaffold plan** for a `ModelAdapter` interface and Phase D package spec, then implement adapter + tests in a staging branch/worktree without touching Phase 3 artifacts or public config. Do not replace production/default model yet.

## 8) Risk Assessment
- **High**: wrong feature mapping could produce silently incorrect clinical-looking predictions.
- **High**: pickle/runtime incompatibility could fail at load or behave inconsistently.
- **Medium**: UI/output contract drift may confuse users or hide limitations.
- **Medium**: final-model vs fold-ensemble semantics may be misrepresented.
- **Policy/Scientific**: no external/prospective clinical validation; PID320 unresolved; Phase F limitations remain.

## 9) Final Recommendation
**NOT READY** for direct HTML v3 integration of Phase D artifacts. **READY** for a controlled, approval-gated adapter design/implementation phase.
