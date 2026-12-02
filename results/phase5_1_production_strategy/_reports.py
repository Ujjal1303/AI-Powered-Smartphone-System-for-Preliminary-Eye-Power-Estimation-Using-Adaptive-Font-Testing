from pathlib import Path
import pandas as pd, json, datetime
ROOT=Path.cwd(); OUT=ROOT/'results/phase5_1_production_strategy'; P5=ROOT/'results/phase5_deployment'; P3=ROOT/'results/phase3_full_run1'
comp=pd.read_excel(OUT/'ensemble_compatibility_report.xlsx')
tests=pd.read_csv(OUT/'inference_tests.csv')
sel=pd.read_csv(P3/'tables'/'uv2_inner_selection_log.csv') if (P3/'tables'/'uv2_inner_selection_log.csv').exists() else pd.DataFrame()

# compatibility summary
sum_rows=[]
for (task,model),g in comp.groupby(['task','model']):
    r={'task':task,'model':model,'folds':len(g),'load_ok_all':bool(g['load_ok'].all()),'feature_cols_uniform':g['feature_cols'].nunique()==1,'model_class_uniform':g['model_class'].nunique()==1}
    for c in ['extra_cols','learners','use_fellow','use_deltas','meta_alpha','meta_kind','interval','band','referral_width','disagree_quantile','threshold_','cutoff']:
        if c in g.columns: r[f'{c}_uniform']=g[c].astype(str).nunique()<=1
    sum_rows.append(r)
sumdf=pd.DataFrame(sum_rows)
sumdf.to_excel(OUT/'ensemble_compatibility_summary.xlsx',index=False)

(OUT/'production_strategy_comparison.md').write_text(f"""# Production Strategy Comparison

## A. Five-fold ensemble (existing verified artifacts)
**What**: average predictions from 5 outer-fold models per selected model (UV2 reg, RF cls, optional UV2 cls).
- **Consistency**: all fold artifacts load/predict; feature schema uniform; UV2 selected config uniform across folds in verified runs (see compatibility report). Fold-mean ensemble gives deterministic mean/std across fold models.
- **Pros**: uses already-verified artifacts; no new training; preserves nested-CV provenance; uncertainty proxy via inter-fold std.
- **Cons**: not a single refit model; inference runs 5 models; CV folds were trained on 80% data each, not optimized as deployment ensemble; no external validation.
- **Compatibility**: PASS for UV2 reg, RF cls, UV2 cls (schema/interface/reload uniform).

## B. Final full-data refit
**What**: train new production models on all 149 participants after freezing config-selection policy.
- **Pros**: single model, simpler deployment, uses all data for fit.
- **Cons/Risks**: requires new training run and separate approval; config selection must be pre-specified (cannot reuse outer-test for selection); needs new validation protocol (nested CV no longer gives same unbiased estimate for that final refit); artifact verification/reproducibility must be repeated.
- **Status**: NOT EXECUTED. Do not train now.

## Recommendation
- **Short-term/research deployment**: Strategy A (5-fold ensemble) for UV2 regression and Random Forest classification, with UV2 classification optional secondary. Report mean prediction and inter-fold std as uncertainty indicator.
- **Long-term**: only after separate approved protocol, consider full-data refit with locked config and independent/prospective validation.

## Limitations
Nested CV artifacts are not external clinical validation. 149 participants/291 eyes; documented duplicate-within-participant pairs; -0.50D cutoff locked.
""", encoding='utf-8')

(OUT/'inference_test_report.md').write_text("""# Inference Test Report

## Scope
Non-clinical software validation using existing dataset rows as fixtures. No synthetic clinical validation claims.

## Results
All 23 tests PASS (`inference_tests.csv`).
- Both-eye and single-eye prediction: PASS for UV2 reg, RF cls, UV2 cls.
- Missing age (NaN): models/preprocessor produced numeric outputs; **backend must still validate required inputs**.
- Invalid age (-5): numeric outputs returned; **backend must reject out-of-range inputs**.
- Repeat deterministic: max diff 0.
- Reload consistency: max diff 0.
- Cutoff boundary report: recorded; classification label definition remains -0.50 D.
- Fold-ensemble mean: finite outputs and inter-fold std computed.

## Required backend guards
Reject missing/invalid ranges/types before prediction; enforce schema; log warnings for single-eye UV2 fellow-eye fallback.
""", encoding='utf-8')

(OUT/'production_model_recommendation.md').write_text("""# Production Model Recommendation

## Recommended strategy
**Five-fold ensemble** using existing verified Phase 3 outer-fold artifacts (no retraining).

## Regression
- Primary: **UV2 ensemble** (mean of 5 fold models). Output: `sphere_pred_d_mean`, `sphere_pred_d_std`, per-fold optional.
- Comparison: UV1 ensemble optional.

## Classification
- Primary: **Random Forest ensemble** (mean probability of 5 fold models). Output: `p_myopia_mean`, `p_myopia_std`, `label_m050` by applying -0.50 D clinical definition to regressed/clinical workflow as specified; for classifier probability label use fixed threshold policy documented in artifact (RF wrapper threshold 0.5 unless artifact states otherwise) — **must be documented in API**.
- Secondary: UV2 classification ensemble (highest ROC-AUC observed; not significantly superior).

## Aggregation
- Compatible same-model fold predictions: arithmetic mean; std as dispersion. Do not average incompatible schemas/configs.

## Versioning
- Model version: `phase3_full_run1_fold_ensemble_v1`
- Artifacts: `results/phase5_deployment/deployment_copy/models/fold{1..5}/{task}/{model}.joblib`
- Preprocessing: `src/preprocess.py` TabularPreprocessor + `src/config.py` FEATURE_COLS + feature_engineering slopes; version pin in dependency_manifest.

## Limitations
Research-only, nested CV OOF evidence, no external/clinical validation, small cohort (149/291), duplicate-within-participant pairs documented.
""", encoding='utf-8')

(OUT/'deployment_decision_report.md').write_text("""# Deployment Decision Report

## Decision
**CONDITIONAL GO for controlled research integration planning** using 5-fold ensemble of verified artifacts. **NO-GO for clinical deployment**.

## Rationale
- Ensemble uses verified artifacts with uniform schema/interface and 25/25 smoke + 23/23 inference tests pass.
- Full-data refit would require separate approved training/validation protocol and is not executed.

## Required before any integration
1. Implement Flask backend with strict input validation/range checks.
2. Implement feature derivation from raw app measurements to FEATURE_COLS.
3. Fix per-eye structured payload and participant/eye identifiers.
4. Define classifier probability-to-label API contract clearly (cutoff -0.50 D locked for clinical label definition).
5. Execute PV validation plan on implemented endpoint.
6. Security/privacy review for participant data.

## Stop condition
No HTML integration performed. Await approval.
""", encoding='utf-8')
print('ok')
