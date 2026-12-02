# PHASE12 Model Reproducibility Report

- **Generated (UTC):** 2026-11-28T16:38:26.647735Z
- **Scope:** Read-only frozen-model reproducibility and prediction-consistency audit. No retraining, no hyperparameter/threshold/cutoff changes, no dataset/saved-model changes, no deployment/HTML changes.
- **Integrity baseline:** `C:\Users\User\AppData\Local\Temp\opencode\phase12_baseline.json` (2,218 files, pre-run). Post-run verification recorded below.

## 1. Frozen Model Inventory

- Inventory file: `frozen_model_artifact_inventory.csv` (219 rows).
- Categories: phase3_full_run1_model=80, integrated_app_models_meta=34, phase5_deployment_copy=27, integrated_app_artifact=25, phase5_deployment_root=14, legacy_models_dir=14, script=12, prediction_or_data=10, manifest_or_config=3.
- Missing expected paths: results/phase5_deployment/config/config.yaml.

### 1.1 Canonical deployed artifacts (Lineage A / deployment)

| Artifact set | Path | Role | Notes |
|---|---|---|---|
| Deployed fold models | `integrated_app/models/artifacts/fold{1..5}/{cls,reg}/*.joblib` | InferenceService/model_loader runtime | 25 files: cls/{Random_Forest,UV1,UV2}, reg/{UV1,UV2}; byte-identical to phase3 and deployment_copy |
| Phase 3 originals | `results/phase3_full_run1/models/fold{1..5}/{cls,reg}/*` | Training output frozen artifacts | Includes all 7 models × 5 folds × 2 tasks + MLP .keras; UV2/RF/UV1 deployed subset matches byte-for-byte |
| Deployment copy | `results/phase5_deployment/deployment_copy/models/fold{1..5}/...` | Phase 5 deployment package copy | Byte-identical to deployed and phase3 for deployed subset |
| Legacy v3 artifacts | `models/*.pkl`, `models/nn_hyperopia.keras` | train_models_v3 / earlier lineage | Not per-fold CV artifacts; cannot reproduce PRIMARY CV rows without retraining |

### 1.2 Hash/manifest consistency

| Check | Result | Evidence |
|---|---:|---|
| Deployed vs phase3 vs deployment_copy SHA-256 (25 artifacts) | PASS (25/25 match) | Step 2 hash compare; same sizes/hashes across all three locations |
| `integrated_app/models/MANIFEST.csv` SHA-256 verification | 51/52 OK, 1 note | `PACKAGE_METADATA.json` listed as source=`generated` in MANIFEST but file exists at `integrated_app/models/PACKAGE_METADATA.json` with matching SHA-256/size (839 bytes); treated as metadata packaging note, not a model artifact mismatch |
| Feature cols uniform across deployed artifacts | PASS | All 25 inspected artifacts report same 11 FEATURE_COLS |
| Cutoff in artifact metadata | `None` field in top-level metadata; model/runtime cutoff is `MYOPIA_CUTOFF=-0.50` | `config/config.yaml`, `phase3_full_run1.py`, `inference_service.py` all -0.50; UVModel/HybridUV2 internal threshold_ is probability threshold, separate from myopia label cutoff |

## 2. Feature / Preprocessing / Artifact-Loading Verification

| Check | Result | Evidence |
|---|---|---|
| FEATURE_COLS parity | PASS | `src/config.py` == `integrated_app/models/source/config.py` == `config/config.yaml` == deployed artifact `feature_cols` (11 cols): age, gender, near_accuracy, near_response_time, near_min_font_mm, far_accuracy, far_response_time, far_min_font_mm, latency_slope, far_latency_slope, acc_reserve_ratio |
| Feature ordering | PASS | Same ordered list in config and artifact metadata; sklearn wrappers use `df[FEATURE_COLS].values.astype(float)` / transform; UV1 uses `[['participant_id','eye']+FEATURE_COLS]` |
| Preprocessing / imputation | PASS (by artifact inspection + code) | RandomForest wrapper stores `transform` dict with imputer/clip_bounds/scaler/preprocessor; `fit_predict_one` uses `fit_transforms(Xtr_raw, FEATURE_COLS)` fitted on train fold only; UV1/UV2 carry internal fitted state in pickled model. Legacy `models/imputer.pkl`/`scaler.pkl` are lineage-B/v3 artifacts, not used by deployed phase3 ensemble. |
| UV2 fellow-eye features | PASS (code+metadata) | `uv_model_v2.build_v2_features` computes fellow lookup within passed df; deployment passes both eyes when available; `inference_service` passes whole request df to `predict_full`. UV2 reg selected candidates: folds1,2,5 `uv2_run_uv2_selected` (et,rf,xgb; use_fellow=True,use_deltas=False,extra_ff=True,30 extra cols); folds3,4 `uv2_v3default`. UV2 cls: fold2 `uv2_run_uv2_selected`, others `uv2_v3default`. |
| Missing-value / runtime behavior | PASS for archived tests | `inference_tests.csv` reproduction: missing age NaN and invalid age -5 produced finite outputs identical to archived (max diff 0.0) but deployment must still validate/reject invalid ranges at API boundary; this is a model-numeric behavior note, not a validation bypass. |
| Deployed pipeline loads intended artifacts | PASS | `model_loader.py` loads `models/artifacts/fold{1..5}/{task}/{model}.joblib` for MODEL_SPECS reg_uv2/cls_rf/cls_uv2; hashes match MANIFEST/phase3; inference uses `p3.prepare_uv_df` and `mdl.predict_full` as in phase3. |

## 3. Reproduced Predictions vs Archived Outputs

### 3.1 R1 - Phase 3 CV OOF predictions (primary)

- Source: `results/phase3_full_run1/predictions/outer_test_predictions_all.csv` (4,074 rows, 14 model/task groups × 291, split=outer_test).
- Reproduction: load saved fold artifacts from `results/phase3_full_run1/models/fold{f}/{task}/{model}.joblib`, run `load_eye_data()` (same frozen data+fold assignment), predict on corresponding outer-test fold rows, compare y_pred (and y_prob where present).
- Tolerance policy: exact==0; near-exact<=1e-12; pass<=1e-9; warn 1e-9..1e-6; fail>1e-6 or missing/error.

| Task | Model | Folds OK | n compared | max |y_pred diff| | max |y_prob diff| | <=1e-9 |
|---|---|---:|---:|---:|---:|:---:|
| cls | Baseline_majority | 5/5 | 291 | 0.000e+00 | 0.000e+00 | PASS |
| cls | Logistic_Regression | 5/5 | 291 | 0.000e+00 | 1.110e-16 | PASS |
| cls | MLP | 5/5 | 291 | 0.000e+00 | 1.110e-16 | PASS |
| cls | Random_Forest | 5/5 | 291 | 0.000e+00 | 0.000e+00 | PASS |
| cls | UV1 | 5/5 | 291 | 0.000e+00 | 1.110e-16 | PASS |
| cls | UV2 | 5/5 | 291 | 0.000e+00 | 3.886e-16 | PASS |
| cls | XGBoost | 5/5 | 291 | 0.000e+00 | 1.110e-16 | PASS |
| reg | Baseline_mean | 5/5 | 291 | 4.441e-16 | NA | PASS |
| reg | Linear_Regression | 5/5 | 291 | 4.441e-16 | NA | PASS |
| reg | MLP | 5/5 | 291 | 8.882e-16 | NA | PASS |
| reg | Random_Forest | 5/5 | 291 | 8.882e-16 | NA | PASS |
| reg | UV1 | 5/5 | 291 | 1.332e-15 | 1.110e-16 | PASS |
| reg | UV2 | 5/5 | 291 | 8.882e-16 | 2.220e-16 | PASS |
| reg | XGBoost | 5/5 | 291 | 4.441e-16 | NA | PASS |

**R1 overall:** 70/70 groups OK; 4074 predictions compared; max abs y_pred diff=1.332e-15; all within 1e-9=True.

### 3.2 R2 - Deployment inference tests

- Source: `results/phase5_1_production_strategy/inference_tests.csv` (25 rows). Generator: `results/phase5_1_production_strategy/_eval2.py` (read-only inspected; not rerun because it overwrites outputs).
- Reproduction: used deployed `integrated_app/models/artifacts/fold1..5` (byte-identical to deployment_copy) with same fixture logic (first both-eyes participant from `p3.load_eye_data()` sorted by participant_id/eye) and same prediction path.

| Test | OK | max abs diff | Status |
|---|:---:|---:|---|
| reg/UV2/both_eyes | PASS | 0.0 | OK |
| reg/UV2/single_eye | PASS | 0.0 | OK |
| cls/Random_Forest/both_eyes | PASS | 0.0 | OK |
| cls/Random_Forest/single_eye | PASS | 0.0 | OK |
| cls/UV2/both_eyes | PASS | 0.0 | OK |
| cls/UV2/single_eye | PASS | 0.0 | OK |
| reg/UV2/missing_age_nan | PASS | 0.0 | OK |
| cls/Random_Forest/missing_age_nan | PASS | 0.0 | OK |
| cls/UV2/missing_age_nan | PASS | 0.0 | OK |
| reg/UV2/invalid_age_negative | PASS | 0.0 | OK |
| cls/Random_Forest/invalid_age_negative | PASS | 0.0 | OK |
| cls/UV2/invalid_age_negative | PASS | 0.0 | OK |
| reg/UV2/repeat_deterministic | PASS | 0.0 | OK |
| reg/UV2/reload_consistency | PASS | 0.0 | OK |
| cls/Random_Forest/repeat_deterministic | PASS | 0.0 | OK |
| cls/Random_Forest/reload_consistency | PASS | 0.0 | OK |
| cls/UV2/repeat_deterministic | PASS | 0.0 | OK |
| cls/UV2/reload_consistency | PASS | 0.0 | OK |
| reg/UV2/fold_ensemble_mean | PASS | 0.0 | OK |
| cls/Random_Forest/fold_ensemble_mean | PASS | 0.0 | OK |
| cls/UV2/fold_ensemble_mean | PASS | 0.0 | OK |
| cls/Random_Forest/cutoff_boundary_report | PASS | 0.0 | OK |
| cls/UV2/cutoff_boundary_report | PASS | 0.0 | OK |

**R2 overall:** 23/23 PASS; max abs diff=0.0.

### 3.3 R3 - PRIMARY v3 CV+holdout predictions

- Source: `results/tables/primary_per_participant_predictions.csv` (4,200 rows; 12 model/task groups × 350 = 291 CV + 59 holdout; analysis=PRIMARY).
- **Status: NOT REPRODUCIBLE WITHOUT RETRAINING (prohibited).**
- Reason: CV rows were produced by `src/train_models_v3.py` using StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42) with a different fold split than `results/phase2/fold_assignment.csv` outer folds; no per-fold CV model artifacts are archived. Holdout rows overlap CV participants (known limitation, documented in prior audits) and no unambiguous holdout-only fitted artifact mapping is archived. Numeric comparison not performed; archived file retained as reference.

## 4. Bilateral / Identical-Feature Consistency Audit

Audit file: `bilateral_feature_consistency_audit.csv`.

- Eye-level two-eye participants (CV cohort): **142**.
- Canonical 11-feature identical across eyes (eye_level): **47** participants.
- Canonical-identical + OD!=OS sphere: **2** participants; pids=[31, 209].
- Identical canonical features with different archived predictions (key models reg/UV2, reg/UV1, reg/RF, cls/UV2, cls/RF, cls/UV1): **0** flags.

### 4.1 Scope difference vs Phase 11

- Phase 11 prediction_dataset scope: same_participant_left_right_identical=175, class-a+OD!=OS=21, primary members=[31, 201, 209].
- Phase 12 scope here is the **canonical 11-feature CV modelling cohort** (`data/processed/eye_level_dataset.csv`, 149 participants / 291 eye rows). Criteria differ (file-level/raw-measurement identity vs canonical 11-feature identity) and cohorts differ; numbers must not be conflated.

### 4.2 Focus participants 31, 201, 209

| PID | In eye_level CV? | Canonical 11 identical? | OD!=OS? | Archived key-model preds identical across eyes? | Notes |
|---:|:---:|:---:|:---:|:---:|---|
| 31 | Yes (2 eyes, left/right) | Yes | Yes (-1.75/-1.50) | Yes (no differing archived preds in key models) | Deterministic model behavior on identical canonical/fellow features yields identical predictions; per-eye absolute error differs because true sphere differs. |
| 201 | Partial (1 eye row in eye_level: right, sphere -2.0) | Not assessable as bilateral pair in CV | Not assessable in CV pair | N/A | Phase 11 flagged in prediction_dataset; in current CV eye_level only one eye is present, so bilateral CV audit cannot be completed; NOT FOUND as two-eye CV pair. |
| 209 | Yes (2 eyes) | Yes | Yes (-3.20/-3.25) | Yes | Same deterministic-identical-feature behavior as PID 31. |

## 5. Metric Consistency (CV vs Deployment)

**CV metrics below are recomputed from archived `outer_test_predictions_all.csv` (pooled outer-test OOF). They are CV OOF metrics, not deployment/clinical validation metrics.**

| Task | Model | n | MAE/RMSE/R2 or Acc/F1/AUC | Brier | Repro max diff | Status |
|---|---|---:|---|---:|---:|---|
| cls | Baseline_majority | 291 | Acc=0.652921, F1=0.790021, Sens=1.000000, Spec=0.000000, ROC_AUC=0.500000, PR_AUC=0.652921 | 0.347079 | 0.000e+00 | IDENTICAL_WITHIN_TOLERANCE |
| cls | Logistic_Regression | 291 | Acc=0.883162, F1=0.907609, Sens=0.878947, Spec=0.891089, ROC_AUC=0.972329, PR_AUC=0.984864 | 0.073271 | 0.000e+00 | IDENTICAL_WITHIN_TOLERANCE |
| cls | MLP | 291 | Acc=0.876289, F1=0.903226, Sens=0.884211, Spec=0.861386, ROC_AUC=0.962272, PR_AUC=0.979501 | 0.087024 | 0.000e+00 | IDENTICAL_WITHIN_TOLERANCE |
| cls | Random_Forest | 291 | Acc=0.917526, F1=0.937824, Sens=0.952632, Spec=0.851485, ROC_AUC=0.971548, PR_AUC=0.983034 | 0.061350 | 0.000e+00 | IDENTICAL_WITHIN_TOLERANCE |
| cls | UV1 | 291 | Acc=0.917526, F1=0.935829, Sens=0.921053, Spec=0.910891, ROC_AUC=0.974831, PR_AUC=0.984576 | 0.065412 | 0.000e+00 | IDENTICAL_WITHIN_TOLERANCE |
| cls | UV2 | 291 | Acc=0.917526, F1=0.936170, Sens=0.926316, Spec=0.900990, ROC_AUC=0.978166, PR_AUC=0.987420 | 0.058156 | 0.000e+00 | IDENTICAL_WITHIN_TOLERANCE |
| cls | XGBoost | 291 | Acc=0.907216, F1=0.929504, Sens=0.936842, Spec=0.851485, ROC_AUC=0.974049, PR_AUC=0.985639 | 0.074516 | 0.000e+00 | IDENTICAL_WITHIN_TOLERANCE |
| reg | Baseline_mean | 291 | MAE=1.696836, RMSE=2.105819, R2=-0.009148, MedAE=1.619957, <=0.50D=0.151203 |  | 4.441e-16 | IDENTICAL_WITHIN_TOLERANCE |
| reg | Linear_Regression | 291 | MAE=0.704578, RMSE=1.016242, R2=0.764979, MedAE=0.446423, <=0.50D=0.549828 |  | 4.441e-16 | IDENTICAL_WITHIN_TOLERANCE |
| reg | MLP | 291 | MAE=0.697862, RMSE=1.052147, R2=0.748078, MedAE=0.414336, <=0.50D=0.556701 |  | 8.882e-16 | IDENTICAL_WITHIN_TOLERANCE |
| reg | Random_Forest | 291 | MAE=0.649678, RMSE=0.993806, R2=0.775242, MedAE=0.402500, <=0.50D=0.560137 |  | 8.882e-16 | IDENTICAL_WITHIN_TOLERANCE |
| reg | UV1 | 291 | MAE=0.662668, RMSE=1.010941, R2=0.767424, MedAE=0.334254, <=0.50D=0.560137 |  | 1.332e-15 | IDENTICAL_WITHIN_TOLERANCE |
| reg | UV2 | 291 | MAE=0.634666, RMSE=0.983135, R2=0.780042, MedAE=0.383805, <=0.50D=0.577320 |  | 8.882e-16 | IDENTICAL_WITHIN_TOLERANCE |
| reg | XGBoost | 291 | MAE=0.765256, RMSE=1.212298, R2=0.665550, MedAE=0.362591, <=0.50D=0.549828 |  | 4.441e-16 | IDENTICAL_WITHIN_TOLERANCE |

- **Deployment inference-test reproducibility:** 23/23 tests matched archived numeric outputs within 1e-9 (max diff 0.0). This confirms deployment artifact loading/prediction consistency for the archived fixture, not clinical performance.
- **No clinical validation claim:** No genuine prospective clinical validation exists; Tier-2 replayed/software-audit metrics remain separate from CV and are not reinterpreted as clinical validation here.

## 6. Integrity / Safety Check

- Pre-run baseline: `C:\Users\User\AppData\Local\Temp\opencode\phase12_baseline.json` captured 2,218 files (excluded .venv, browser_artifacts, .git, __pycache__).
- Post-run verification (same exclude rules, SHA-256): baseline=2218, current=2223, added=5, removed=0, modified=0.
- Added files are exactly the 5 expected Phase 12 deliverables: PHASE12_MODEL_REPRODUCIBILITY_REPORT.md, rozen_model_artifact_inventory.csv, prediction_reproduction_comparison.csv, ilateral_feature_consistency_audit.csv, model_reproducibility_metrics.json.
- No existing baseline artifact was modified or removed.
- No retraining performed. No hyperparameters/thresholds/cutoffs changed. No dataset/saved-model/deployment/HTML modified. No previous phase deliverable overwritten.

## 7. Limitations / NOT FOUND

- `results/tables/primary_per_participant_predictions.csv` (PRIMARY v3 lineage) CV rows not reproducible from saved artifacts without retraining (prohibited); per-fold artifacts not archived. Status recorded as NOT_REPRODUCIBLE_WITHOUT_RETRAINING.
- PID 201 is not a two-eye pair in `data/processed/eye_level_dataset.csv` (only right eye row present); Phase 11 prediction_dataset bilateral flag cannot be fully re-audited in CV eye_level scope.
- Raw measurement columns were not present in `data/processed/eye_level_dataset.csv` for a raw-L/R identity test in this script; canonical 11-feature identity was audited. Phase 11 raw-measurement identity (175) remains the prediction_dataset/file-level finding.
- PACKAGE_METADATA.json MANIFEST `source` field is `generated` but file exists and hash matches; packaging metadata inconsistency noted, not a model-artifact integrity failure.
- No genuine prospective clinical validation records exist; no clinical validation claimed.
