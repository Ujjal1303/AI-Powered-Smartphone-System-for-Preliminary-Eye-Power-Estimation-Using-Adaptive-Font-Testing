# Phase 2.1 Final Training Preflight Report

**Status:** DRY-RUN ONLY. No predictive model fit, no hyperparameter tuning, no trained model artifacts generated. All existing files preserved.

## GO / NO-GO
**CONDITIONAL GO** for Phase 2 training execution after explicit approval.

Conditions before execution:
1. Obtain explicit user approval to train.
2. Implement training as new versioned scripts/outputs (no overwrites).
3. Enforce locked -0.50 D cutoff in all wrappers; remove historical -0.25 monkeypatch behavior for Phase 2.
4. Use pre-registered UV2 candidate set + inner-CV-only selection; never outer-test selection.
5. Keep independent external validation cohort as required future step for external validation claims.

## 1. UV2 Configuration Freeze
- Architecture preserved: `HybridUV2` (`src/uv_model_v2.py`) unchanged.
- Base learners available: ridge, et, xgb, rf, cat, hgb, xgbh. v3 default: ridge,et,xgb,rf,cat. run_uv2 selected: et,rf,xgb.
- Pre-registered candidate/space documented in `results/phase2_1/uv2_config_freeze.yaml`.
- Meta-model: Ridge/OLS, alpha candidates [0.1,1,5,25]; run_uv2 selected alpha 25.
- Fellow-eye: enabled, lookup only within split-permitted df by participant opposite eye; no raw-file lookup; no fellow labels/sphere/diagnosis; missing fellow -> NaN then train median.
- Feature selection: none by default; if used, inner-train only.
- Imputation/scaling: train-partition median impute; latency slope ?3? clip; StandardScaler for baselines; HybridUV2 internal train-median prep.
- Conformal: enabled, interval 0.92, finite-sample correction, OOF/calibration within training scope only.
- Threshold: macro-F1 over linspace(0.2,0.8,61) on OOF/inner validation only; classification cutoff locked at -0.50 D.
- Selection strategy: nested CV inner selection only; no outer-test use.

## 2. MLP Compatibility
- TF 2.16.1, Keras 3.12.4, sklearn 1.4.2, xgboost 3.2.0, catboost 1.2.10. CPU available, no GPU detected.
- Existing v3 MLP architecture compatible: Dense(64,relu)-Dropout(0.2)-Dense(32,relu)-Dense(1), Adam 1e-3, huber/binary_crossentropy, EarlyStopping patience 10, seed 42.
- Input dim 11 canonical features verified after v3-compatible rename/derivation. Preprocessing compatible via train-only fit_transforms.
- Verdict: **GO (conditional, CPU-only)**. See `mlp_compatibility_report.md`.

## 3. Participant-Level Stratification Audit
- `results/phase2/fold_assignment.csv`: 291 rows, 149 participants, 5 outer folds, inner folds 1-5 present. No participant overlap; no participant split across outer/inner folds. Both eyes remain together.
- **Conflicting eye-level -0.50 labels (3 participants, no eyes discarded):**
  - PID 87 (outer 5): spheres -0.5,-0.35 -> labels normal,myopia at -0.50
  - PID 307 (outer 4): spheres -0.5,0.0 -> normal,myopia
  - PID 311 (outer 5): spheres -0.5,-0.25 -> normal,myopia
- **Participant-level stratification rule:** participant labeled `myopia` if any included eye has `sphere <= -0.50 D`, else `normal`; used for StratifiedGroupKFold stratification/grouping. Eye-level targets remain per-eye and are not discarded.

### Fold class distributions (from `fold_validation.xlsx`)
| Outer | Test P | Test P myopia/normal | Test eyes myopia/normal | Train P myopia/normal |
|---:|---:|---:|---:|---:|
| 1 | 30 | 20/10 | 38/20 | 79/40 |
| 2 | 30 | 18/12 | 35/24 | 81/38 |
| 3 | 30 | 21/9 | 40/18 | 78/41 |
| 4 | 30 | 20/10 | 40/19 | 79/40 |
| 5 | 29 | 20/9 | 37/20 | 79/41 |

## 4. Dry-Run Checks (executed, no fit/tuning)
- Dataset load: PASS
- Feature schema validation (after v3 rename/derivation): PASS
- Fold generation/separation assertions: PASS
- Preprocessing pipeline construction: PASS
- Model import checks: PASS (uv_model, uv_model_v2, sklearn, xgboost, catboost, tensorflow)
- UV1/UV2 feature dimension/module checks: PASS (UV2 default cols 31; cutoffs -0.5)
- MLP build/compile compatibility: PASS

## 5. Deliverables
- `results/phase2_1/final_preflight_report.md`
- `results/phase2_1/fold_validation.xlsx`
- `results/phase2_1/uv2_config_freeze.yaml`
- `results/phase2_1/mlp_compatibility_report.md`
- `results/phase2_1/training_readiness_checklist.md`

## Preservation
All existing datasets, scripts, models, results, and figures preserved. No deletions/overwrites outside `results/phase2_1`.
