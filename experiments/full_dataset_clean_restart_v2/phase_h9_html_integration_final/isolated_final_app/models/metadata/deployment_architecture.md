# Phase 5 — Proposed Deployment Architecture

## Principle
Keep model prediction logic separate from UI. No new clinical claims. Locked cutoff -0.50 D.

## Components
1. **Existing HTML frontend** (`data/data_collection_tool.html.html` currently; production app TBD)
   - Collects per-eye near/far visual test responses, RTs, blur, age/gender/participant metadata.
   - Sends structured JSON to backend; displays returned predictions with disclaimers.
2. **Python Flask backend (proposed, not implemented)**
   - Endpoint: `POST /api/predict` (per-eye or both-eyes payload).
   - Validates schema/ranges; rejects invalid/missing required features.
   - Loads verified model artifacts and preprocessing config at startup.
   - Computes engineered features via shared preprocessing module (train-fitted logic reproduced with frozen config; no refit on request).
   - Returns regression sphere estimate, classification probability/label at -0.50 D, model/version metadata, warnings.
3. **Shared preprocessing pipeline**
   - Source of truth: `src/config.py` FEATURE_COLS, `src/preprocess.py` TabularPreprocessor behavior, `src/feature_engineering.py`.
   - Compute: `near_min_font, near_accuracy, near_response_time, latency_slope, far_min_font, far_accuracy, far_response_time, far_latency_slope, age, cs_factor, A_max`.
   - UV1/UV2 internal feature building uses saved model code/classes; provide `participant_id, eye` and both eyes when available for fellow-eye features.
4. **Model artifacts (deployment copy, read-only)**
   - `deployment_copy/models/fold*/reg/UV2.joblib`
   - `deployment_copy/models/fold*/cls/Random_Forest.joblib`
   - UV1/UV2 comparison artifacts optional. 
   - Nested CV produced 5 fold models per task; deployment must choose strategy: ensemble-average fold models, or retrain-final-on-all-data only under separate approved protocol. **Current artifacts are CV fold models, not a single approved production model.**

## Data flow
Frontend measurements -> JSON -> Flask validation -> feature derivation (shared) -> model predict -> response `{sphere_pred_d, cls_prob_myopia, cls_label_m050, cutoff:-0.50, model_name, model_version, warnings, disclaimer}`.

## Safety/claims
- Display: “Research screening estimate; not a clinical diagnosis. Requires professional eye examination.”
- Never change cutoff. Never hide missing-feature/low-confidence warnings.
- Log predictions/inputs only with appropriate privacy controls; no PII in public logs.

## Gaps blocking integration
- No Flask backend currently in repo; data collection tool is standalone HTML exporting CSV.
- App does not emit per-eye structured features matching FEATURE_COLS; needs transformation layer.
- CV fold artifacts require approved productionization strategy (ensemble or approved final refit) before clinical/research deployment.
