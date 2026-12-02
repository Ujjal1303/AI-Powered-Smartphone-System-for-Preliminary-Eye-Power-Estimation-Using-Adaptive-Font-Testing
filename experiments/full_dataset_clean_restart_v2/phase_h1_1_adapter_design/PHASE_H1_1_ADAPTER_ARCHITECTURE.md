# PHASE H1.1 — Model Adapter Architecture

Generated: 2026-11-29
Mode: DESIGN/READ-ONLY. No code/model/HTML/deployment changes. No predictions/server.

## 1. Existing Model Contract (Current HTML v3 / Phase 3)

### 1.1 Flow
1. `templates/index.html` builds payload and POSTs `/api/predict`.
2. `app.py` validates via `validation.py`, builds features via `app_feature_engineering.py`, calls `InferenceService.predict()`.
3. `InferenceService` loads Phase 3 fold ensembles from `integrated_app/models/artifacts/fold{1..5}/{reg,cls}/*.joblib`.
4. Response is JSON rendered by UI. `model_loader.py` exists as alternate loader; adapter design must prevent loader-contract drift.

### 1.2 Request contract
Required: `participant_id` (`^[A-Za-z0-9_-]{1,64}$`), `age` 5-50, `eyes` with >=1 of `right/left`.
Per eye: near sizes 8,5,3,2,1.5mm; far 16,10,6,4,3mm; fields `near_rt_*`, `near_correct_*`, optional `near_blur_*`, `far_rt_*`, `far_correct_*`, optional `far_blur_*`.
`correct_format`: `letter_counts_0_5` or `binary_pass_flags_0_1`; ambiguous all-0/1 values rejected unless explicit. `schema_version` optional (`v2_letter_counts`).

### 1.3 Preprocessing/feature contract
`build_feature_df()` outputs per eye: `participant_id, eye`, 11 FEATURE_COLS (`near_min_font, near_accuracy, near_response_time, latency_slope, far_min_font, far_accuracy, far_response_time, far_latency_slope, age, cs_factor, A_max`), raw near/far rt/correct/blur.
Semantics: accuracy = sum(letter counts)/25; min_font = smallest passed size (>=4/5) with fallback 10/20mm; slopes from `feature_engineering.compute_latency_slope/compute_far_latency_slope`; `A_max=max(0,25-0.4*age)`; `cs_factor=max(0.6,1-0.006*max(0,age-20))`. Correct fields normalized to pass flags in raw pass-through columns.

### 1.4 Inference contract
- UV1: `df[['participant_id','eye'] + FEATURE_COLS]`, `model.predict_full(X)`.
- UV2: `p3.prepare_uv_df(df, extra_cols, extra_ff)`, `predict_full`; fellow-eye handling inside model; single-eye warning.
- RF wrapper dict: transform FEATURE_COLS matrix, estimator `predict_proba/predict`.
- 5-fold mean/std ensemble. Primary reg UV2, primary cls RF, secondary cls UV2. Cutoff -0.50D frozen.

### 1.5 Response contract
Top-level: `ok, participant_id, cutoff_d, n_eyes, warnings, disclaimer, results, details, config_summary, input_meta`.
Per-eye: `eye, eye_label, sphere_d_mean, sphere_d_std, classification{primary_model,p_myopia_mean,p_myopia_std,label_by_probability,label_by_sphere_cutoff,cutoff_d}, secondary_classification{...}, regression{...}`. UI also tolerates `model_version, deployment_readiness, regression_unit`.

## 2. Phase D Model Contracts (Observed, no predictions)

Inspected 60 joblib files in `experiments/full_dataset_clean_restart_v2/models/` by loading with `src/uv_model.py`, `src/uv_model_v2.py`, `src/config.py`.

| Family | Files | Class/Format | Task signal | Features | APIs | Key notes |
|---|---:|---|---|---|---|---|
| UV1 | 12 | `uv_model.UVModel` | filename/fold intent; internal heads present | views near/far/full over 11 base + 4 gaps | `predict,predict_full,interval` | `has_cls_=True`, `threshold_` varies; no `predict_proba` method. |
| UV2 | 12 | `uv_model_v2.HybridUV2` | filename; `task` attr observed None | 31 `feature_cols_` incl base+4 gaps+7 near ff+7 far ff+7 own_minus_ff; `extra_ff=False`, `extra_cols=[]` | `predict,predict_full,interval` | learners `[ridge,et,xgb,rf,cat]`; threshold_ varies; needs fellow-eye/ID semantics verified. |
| RF | 12 | sklearn `Pipeline(imp,m)` | estimator type | 36 `feat__*` `feature_names_in_` | `predict` (+`predict_proba` cls) | Imputer inside pipeline; no scaler. |
| Ridge/LogReg | 12 | sklearn `Pipeline(imp,sc,m)` | estimator type | 36 `feat__*` | `predict` (+`predict_proba` cls) | Scaler inside pipeline. |
| XGB | 12 | sklearn `Pipeline(imp,m)` | estimator type | 36 `feat__*` | `predict` (+`predict_proba` cls) | xgboost dependency. |

**Blocking contract gaps**: Phase D naming/paths differ from app loader; no Phase 3 wrapper dict; feat36 schema incompatible with current 11-col app contract; UV2 fellow-eye features required by schema; CI/uncertainty semantics not deployment-validated; catboost/xgboost runtime pinning unverified.

## 3. ModelAdapter Design

### 3.1 Common interface
- `load_model(config)`: validate manifest/hash/size/class/module; load read-only.
- `validate_input(request)`: reuse existing validation + model-specific requiredness/missingness.
- `transform_features(validated_input)`: explicit name-based mapping; exact columns/order/count; no fabrication.
- `predict_regression(features)`: sphere mean D; optional std/CI only if justified.
- `predict_classification(features)`: p_myopia [0,1], thresholds, labels, frozen -0.50D cutoff.
- `format_response(reg, cls, context)`: backward-compatible API + additive staging metadata/warnings.

### 3.2 Adapter classes
- `Phase3EnsembleAdapter` (default): wraps current behavior unchanged.
- `PhaseDUV1Adapter`: UV1 views/gaps; task-specific config; verify `predict_full` output keys.
- `PhaseDUV2Adapter`: 31-col schema incl fellow-eye; reject/fallback only per verified behavior; no fabrication.
- `PhaseDSklearnPipelineAdapter`: 36 feat__ schema for RF/Ridge/XGB/LogReg; use in-artifact preprocessing only.

### 3.3 Staging config
`backend=phase3` default. `phaseD_staging` opt-in with explicit manifest, hash checks, and no public exposure. Optional fallback to Phase 3 only when explicitly configured and labeled; never silent swap.

## 4. Preserve Existing Deployment
- No writes to `integrated_app/models/artifacts`, templates, or current API defaults.
- Keep -0.50D cutoff, 5-fold Phase 3 ensemble, response required fields, and fallback path.
- Phase D artifacts evaluated only through staging config/manifests.

## 5. Prediction Output Compatibility
| Field | Rule |
|---|---|
| sphere_d_mean | Map only from verified regression D output. |
| sphere_d_std | Fold ensemble std only; else null + warning; never fabricate. |
| confidence_interval_d | Only if statistically justified/validated; else omit/null + warning. |
| p_myopia_mean/std | predict_proba/predict_full verified source; [0,1]; std only for ensemble. |
| thresholds/cutoff | Keep `cutoff_d=-0.50`; disclose model probability threshold separately. |
| uncertainty/warnings | Only supported uncertainty; always include research-only/staging limitations. |

## 6. Testing Strategy (design only)
- Schema: missing/extra/order/dtype/range/ambiguous correct_format.
- Loading: manifest/hash/size/class/dependency failures.
- Inference fixtures (non-clinical, no execution now): right/left/bilateral, missing fellow-eye, invalid input.
- Compatibility: Phase 3 default unchanged, required response keys present, cutoff unchanged.
- Reproducibility/safety: deterministic reruns, non-finite rejection, no fabricated CI/std, fallback behavior.

## 7. Recommendation
Feasible only as **staging adapter layer** after explicit approval. Not ready for drop-in replacement or promotion.
