# Evaluation Protocol (Audited)

## PRIMARY v3 (verified from `train_models_v3.py` + prediction file)
- Dataset: `data/processed/eye_level_dataset.csv` (149 participants, 291 eyes, myopia 211/normal 80).
- Tasks: regression (`sphere`) and classification (`label_class` myopia/normal; v3 `MYOPIA_CUTOFF=-0.25`).
- CV: `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)`.
- Grouping: `participant_id` for PRIMARY. No participant overlap per fold asserted.
- Holdout: `GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)` by same group; **not independent** (all 30 holdout participants are within 149 CV participants).
- Preprocessing: `fit_transforms` per fold/holdout; median impute, ?3? clip for latency slopes, StandardScaler fit on train only.
- Models: Baseline, Linear/Logistic Regression, Random Forest, XGBoost, MLP (Keras), HybridUV2.
- HybridUV2 v3 defaults: n_splits=5, random_state=42, interval=0.92, learners=(ridge,et,xgb,rf,cat), use_fellow=True, use_deltas=True, extra_cols=(), extra_ff=False, meta_alpha=1.0, meta_kind=ridge, tail_weight=False, band=0.15, referral_width=1.5, disagree_quantile=0.90. Cutoff monkeypatched to -0.25 during fit/predict.
- Metrics: reg MAE/RMSE/R2/MAE_normal/MAE_myopia/within_0.25/within_0.50; cls accuracy/precision/recall/sensitivity/specificity/F1/macro-F1/ROC-AUC/PR-AUC/confusion. Reported as fold mean/std.

## Historical UV2 runner (`run_uv_v2.py`)
- Fixed split from preprocessed real-only split (126 train / 30 test participants), asserted vs `data/preprocessed_splits.pkl`.
- Model selection 5x5 repeated GroupKFold on TRAIN only; final eval once on fixed test.
- Selected config differs from v3 defaults (et,rf,xgb; raw extra cols; extra_ff; meta_alpha=25; no deltas).
- Diagnosis inspected fixed split (disclosed). Pseudo-label ablation included; calibration preserved for pseudo-refit.

## Reporting rules
- Separate fold-mean, pooled OOF, and holdout metrics.
- Label holdout as internal/non-independent unless replaced by true external cohort.
- State cutoff definition (-0.25 vs -0.50) for all classification metrics.
- Do not present overlapping holdout as external validation.
