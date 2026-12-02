# Production Strategy Comparison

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
