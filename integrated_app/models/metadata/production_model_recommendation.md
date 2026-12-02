# Production Model Recommendation

## Recommended strategy (safest with existing artifacts)
**Five-fold ensemble** for uniform models; heterogeneous UV2 ensembles only with explicit disclosure.

## Regression
- **Primary (research deployment)**: UV2 5-fold ensemble, mean of fold sphere predictions. **Caveat**: fold configs are heterogeneous (inner-CV selected v3default in some folds, run_uv2_selected in others). Report mean, std, and per-fold config.
- **Cleaner alternative**: approved full-data refit with pre-registered config-selection rule (NOT executed).

## Classification
- **Primary**: Random Forest 5-fold ensemble (uniform config). Mean probability across folds; label by model probability threshold (0.5 default in artifact) and separately report clinical -0.50D label definition context.
- **Secondary**: UV2 5-fold ensemble (heterogeneous configs) — optional, disclosed.

## Aggregation
- Mean across folds for same-target outputs; std as dispersion. Do not average incompatible outputs. Do not hide config heterogeneity.

## Versioning / schema
- Model version: `phase3_full_run1_fold_ensemble_v1`
- Artifacts: `results/phase5_deployment/deployment_copy/models/fold{1..5}/{task}/{model}.joblib`
- Input: 11 FEATURE_COLS + participant_id + eye (UV1/UV2 need both when available)
- Output: `sphere_pred_d_mean/std`, `p_myopia_mean/std`, `label`, `cutoff:-0.50`, `model_version`, `warnings`

## Limitations
Research-only; nested CV OOF evidence; no external/clinical validation; small cohort (149/291); duplicate-within-participant pairs documented; UV2 fold-config heterogeneity.
