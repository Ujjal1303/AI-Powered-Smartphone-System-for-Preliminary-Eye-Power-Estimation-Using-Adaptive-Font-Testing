from pathlib import Path
import pandas as pd
ROOT=Path.cwd(); OUT=ROOT/'results/phase5_1_production_strategy'
comp=pd.read_excel(OUT/'ensemble_compatibility_report.xlsx')
# fix summary interpretation in report
(OUT/'production_strategy_comparison.md').write_text("""# Production Strategy Comparison

## A. Five-fold ensemble (existing verified artifacts)
**What**: combine predictions from 5 outer-fold models per selected model (UV2 reg, RF cls, optional UV2 cls).

### Compatibility findings
- **Random Forest cls**: **uniform** across folds (same class/config/feature schema/interface). Fold-probability mean is mechanically and methodologically straightforward.
- **UV2 reg/cls**: **heterogeneous selected configurations** across outer folds (inner-CV selected different pre-registered candidates: `uv2_v3default` vs `uv2_run_uv2_selected`; differs in learners/meta_alpha/use_deltas/extra_cols/extra_ff). Feature schema core and prediction interface are compatible; outputs are same target type. Averaging is mechanically possible but mixes different configs — must be labeled as "heterogeneous fold-ensemble" with explicit caveat.

- **Pros**: uses already-verified artifacts; no new training; preserves nested-CV provenance; inter-fold std available.
- **Cons**: not a single refit model; 5x inference cost; CV folds trained on 80% data each; UV2 config heterogeneity complicates interpretation; no external validation.
- **Inference tests**: 23/23 PASS including fold-ensemble mean, reload, repeat, single/both-eye, missing/invalid input behavior.

## B. Final full-data refit
**What**: train new production models on all 149 participants after freezing config-selection policy.
- **Pros**: single model, simpler deployment, uses all data for fit.
- **Cons/Risks**: requires new training run and separate approval; config selection must be pre-specified (cannot reuse outer-test); needs new validation protocol (nested CV estimate does not directly apply to that final refit); artifact verification/reproducibility must be repeated.
- **Status**: NOT EXECUTED. Do not train now.

## Recommendation
- **RF classification**: Strategy A fold-ensemble is reasonable (uniform config). Mean probability across 5 folds; report std.
- **UV2 regression/classification**: Strategy A possible but **heterogeneous**; if used, disclose config heterogeneity and report per-fold/config metadata. For a single production model, Strategy B with pre-registered config-selection policy is cleaner but requires approved new training/validation.
- **Safest immediate research deployment**: RF cls fold-ensemble (uniform) + UV2 reg fold-ensemble (heterogeneous, disclosed) OR defer UV2 deployment until approved refit strategy.

## Limitations
Nested CV artifacts only; 149 participants/291 eyes; no external/prospective/clinical validation; -0.50D cutoff locked.
""", encoding='utf-8')

(OUT/'production_model_recommendation.md').write_text("""# Production Model Recommendation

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
""", encoding='utf-8')

(OUT/'deployment_decision_report.md').write_text("""# Deployment Decision Report

## Decision
**CONDITIONAL GO for controlled research integration planning**. **NO-GO for clinical deployment**.

## Findings
- RF cls: 5/5 fold artifacts uniform, compatible, 23/23 inference tests pass — safest ensemble candidate.
- UV2 reg/cls: artifacts load/predict and same interface, but **selected configs differ across folds** (heterogeneous). Ensemble mean is mechanically possible but must be disclosed; single refit would be cleaner but requires separate approved training.

## Required before integration
1. Choose and document RF ensemble as cls primary; decide UV2 reg strategy (heterogeneous ensemble disclosed vs. approved refit).
2. Implement Flask backend with strict input validation/range checks.
3. Feature derivation from raw app measurements to frozen FEATURE_COLS.
4. Per-eye structured payload with participant_id/eye; fellow-eye fallback warning.
5. Execute PV validation plan on implemented endpoint.
6. Security/privacy review.

No HTML integration performed. Await approval.
""", encoding='utf-8')
print('ok')
