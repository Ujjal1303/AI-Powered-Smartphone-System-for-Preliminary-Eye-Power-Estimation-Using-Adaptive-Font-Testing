from pathlib import Path
ROOT=Path.cwd(); P5=ROOT/'results/phase5_deployment'
(P5/'model_selection_report.md').write_text("""# Phase 5 — Model Selection Report

## Scope
Deployment preparation only. No retraining/tuning/architecture/cutoff changes. No Phase 3/4 modification. No HTML integration performed.

## Candidates (verified Phase 3 nested CV OOF, n=291 eyes, 149 participants, 5-fold participant-grouped)
| Role | Model | Key metrics (fold mean±SD) | Rationale |
|---|---|---:|---|
| Primary regression | **UV2** | MAE 0.6114±0.0835 D, RMSE 0.9789±0.1693, R² 0.7770±0.0431, within±0.50D 0.6735±0.0883 | Lowest observed mean MAE; best within±0.50D among models. |
| Primary classification | **Random Forest** | F1 0.9378±0.0241, Acc 0.9175±0.0334, ROC-AUC 0.9732±0.0125, PR-AUC 0.9865±0.0061, Brier 0.0634±0.0152 | Highest observed mean F1; strong balanced performance. |
| Classification comparator/alt | **UV2** | F1 0.9362±0.0255, Acc 0.9175±0.0334, ROC-AUC 0.9791±0.0088, PR-AUC 0.9900±0.0038, Brier 0.0610±0.0179 | Highest observed mean ROC-AUC/PR-AUC; small margins vs RF. |
| Comparison | **UV1** | Reg MAE 0.6305±0.0923; Cls F1 0.9358±0.0250, ROC-AUC 0.9759±0.0094 | Preserved as comparison model. |

## Statistical caution
UV1 vs UV2 differences are **not statistically significant** (Reg MAE diff 0.01656, 95% CI [-0.03566,0.06710], p=0.126; Cls Acc diff 0.0000, CI [-0.03029,0.03356], p=0.976, tie-handling documented). Do not claim superiority.

## Separate regression/classification rationale
- Regression predicts continuous sphere (D) for magnitude/severity; classification predicts Myopia vs Normal at locked -0.50 D cutoff for screening flag. Different targets, losses, and error costs.
- Best observed regressor (UV2) and best observed classifier by F1 (RF) are different model families; selecting separately preserves observed task-specific performance.
- Deployment should return both outputs with clear labels and uncertainty/limitations; classification threshold/cutoff remains -0.50 D.

## Deployment selection
- `reg_primary`: UV2 (fold artifacts copied)
- `cls_primary`: Random Forest (fold artifacts copied)
- `cls_secondary`: UV2 (copied for comparison/optional)
- `comparison`: UV1 reg/cls (copied)

## Limitations
Nested CV OOF only; 149 participants/291 eyes; no external/prospective/clinical validation. 45 same-participant left/right identical feature-sphere pairs documented in Phase 4.1; not deleted.
""", encoding='utf-8')

(P5/'deployment_architecture.md').write_text("""# Phase 5 — Proposed Deployment Architecture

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
""", encoding='utf-8')

(P5/'prediction_validation_plan.md').write_text("""# Phase 5 — Prediction Validation Plan

## Goal
Validate deployment pipeline behavior before HTML integration. No fabricated clinical records; use synthetic/simulated input vectors constructed only for software validation, clearly labeled non-clinical.

## Test cases
| ID | Case | Input | Expected behavior |
|---|---|---|---|
| PV-01 | Normal-like | Feature vector yielding sphere > -0.50 D in model output | Reg output numeric; cls label Normal at -0.50 D; no crash |
| PV-02 | Myopic-like | Feature vector yielding sphere <= -0.50 D | Cls label Myopia; probability reported |
| PV-03 | Borderline -0.50 D | Input near decision boundary | Label follows <= -0.50 rule; report probability/uncertainty |
| PV-04 | Missing required feature | Omit `age` or a required font metric | 400/validation error; no prediction; clear message |
| PV-05 | Invalid input | Out-of-range age, negative RT, NaN/Inf, wrong type | Validation error; no crash; no model call |
| PV-06 | Both-eye participant | Left+right records with same participant_id | UV2 fellow-eye features computed; both predictions returned; no leakage across participants |
| PV-07 | Single-eye participant | Only one eye provided | UV2 missing fellow handled by train-median/default behavior; warning emitted |
| PV-08 | Repeated prediction | Same input twice | Identical outputs (deterministic) |
| PV-09 | Model reload consistency | Reload artifact, same input | Output matches within 1e-8 |
| PV-10 | Schema mismatch | Extra/renamed fields | Ignored or rejected per spec; logged |
| PV-11 | Batch size 1 vs many | Single and batch requests | Same per-record outputs |
| PV-12 | Cutoff integrity | Any request | Classification uses -0.50 D only; no configurable override in production mode |

## Execution prerequisites
- Approved production model strategy (single fold/ensemble/approved refit).
- Flask endpoint implemented.
- Test fixtures stored as software-validation fixtures, labeled non-clinical.

## Pass criteria
All cases produce expected behavior; no unhandled exceptions; deterministic repeat/reload; cutoff/feature schema enforced.
""", encoding='utf-8')

(P5/'deployment_readiness_report.md').write_text("""# Phase 5 — Deployment Readiness Report

## Status: **NOT READY FOR CLINICAL DEPLOYMENT / READY FOR CONTROLLED INTEGRATION PLANNING**

## Completed
- Model selection documented with statistical caution (no superiority claim).
- Deployment copy created for UV2 reg, RF cls, UV2 cls, UV1 reg/cls (5 folds each); smoke load/predict passed 25/25.
- Artifact inventory, feature compatibility matrix, dependency manifest, architecture, validation plan created.

## Blockers / required before HTML integration
1. **Production model strategy unresolved**: Phase 3 artifacts are 5 fold-specific CV models. Need explicit approved strategy: fold-ensemble, selected single fold (not recommended), or separate approved final refit on full training data with locked protocol.
2. **No backend API exists**: current app is standalone HTML data collection/export; no Flask prediction service.
3. **Feature transformation gap**: app collects raw per-size responses; backend must derive FEATURE_COLS exactly as frozen pipeline.
4. **Per-eye structured input**: UV1/UV2 require participant_id+eye and benefit from both-eye input for fellow-eye features.
5. **Validation not executed**: PV-01..PV-12 require implemented endpoint and approved non-clinical fixtures.
6. **Clinical/safety review**: research-only; external/prospective validation absent.

## No-change confirmations
- No retraining/tuning/architecture/cutoff changes.
- No Phase 3/4/4.1 outputs modified.
- Original Phase 3 model artifacts untouched; deployment copies only in `results/phase5_deployment/deployment_copy/`.
- No HTML application modified.
""", encoding='utf-8')
print('ok')
