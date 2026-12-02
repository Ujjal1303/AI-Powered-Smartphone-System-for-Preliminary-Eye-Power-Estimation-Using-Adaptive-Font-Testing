# UV1 vs UV2 Deep Audit

**Status:** Verified from source code (read-only audit). No models retrained, no artifacts overwritten.

## Sources inspected
- `src/uv_model.py` (UV1 / `UVModel`)
- `src/uv_model_v2.py` (UV2 / `HybridUV2`)
- `src/train_models_v3.py` (v3 evaluation integration)
- `src/run_uv_v2.py` (UV2 fixed-split selection/evaluation runner)
- `src/run_uv_v2_validation.py` (post-hoc validation)
- `src/preprocess.py`, `src/config.py`, `config/config.yaml`
- Artifacts: `models/uv_model.pkl`, `models/uv_model_v2.pkl` (loaded via source modules)

## 1. UV1 (`src/uv_model.py`)

### Architecture
- Class `UVModel(BaseEstimator, RegressorMixin)` (`uv_model.py:91`).
- 3 views ? 3 learners = **9 level-0 experts** (`:61-64,106-111`).
- Views: `near=NEAR+CTX`, `far=FAR+CTX`, `full=NEAR+FAR+CTX+GAPS`.
- Level-1 fusion/meta: `LinearRegression(positive=True)` default; optional gated Ridge with age/acc_gap/font_gap interactions (`:113-131,169`).
- Level-2a: logistic myopia head on `[fused_oof, tanh(uv_acc_gap)]`; OOF macro-F1 threshold search over `linspace(0.2,0.8,61)` (`:171-180`).
- Level-2b: split-conformal absolute-residual interval, finite-sample quantile correction (`:182-186`).
- Referral: `unsure | wide | disagree` (`:217-224`).

### Features
- `NEAR=['near_min_font','near_accuracy','near_response_time','latency_slope']` (`:61`)
- `FAR=['far_min_font','far_accuracy','far_response_time','far_latency_slope']` (`:62`)
- `CTX=['age','cs_factor','A_max']` (`:63`)
- `GAPS=['uv_acc_gap','uv_font_gap','uv_rt_gap','uv_slope_gap']` from `add_uv_features` far-minus-near contrasts (`:64,68-75`).

### Learners / hyperparameters
- Ridge: `Pipeline(StandardScaler, Ridge(alpha=3.0))`.
- ExtraTrees: `n_estimators=300, min_samples_leaf=1, max_features=0.7, random_state=seed, n_jobs=-1`.
- XGB: `n_estimators=250, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, reg_lambda=5.0, min_child_weight=1, verbosity=0` (`:78-88`).
- Init defaults: `n_splits=5, random_state=42, interval=0.90, referral_width=1.5, disagreement_sd=0.75, meta_alpha=0.3, band=0.15, use_gate=False, disagree_quantile=0.90` (`:92-104`).
- Cutoff: `MYOPIA_CUTOFF=-0.50` (`:65`).

### Training/validation
- `fit`: GroupKFold OOF by provided `groups`; builds OOF expert matrix, cross-fitted meta, refits experts/meta on all train; stores OOF/conformal/head state (`:134-190`).
- `main()`: grouped eval with `GroupShuffleSplit` reps (default 5, test_size=0.25) by participant; saves `results/uv_model_results.csv`, final `models/uv_model.pkl` (`:275-317`).
- `load()` applies saved `models/imputer.pkl` to NEAR+FAR+CTX for inference (`:233-252`).

### Saved artifact (inspected)
- `models/uv_model.pkl`: `UVModel`, 9 experts, 3 views, `interval=0.9`, `threshold_=0.711475...`, `conformal_q_=1.07339`, `meta_alpha=0.3`, `use_gate=False`.

## 2. UV2 (`src/uv_model_v2.py`)

### Architecture
- Class `HybridUV2(BaseEstimator, RegressorMixin)` (`uv_model_v2.py:165`).
- Flat stacked learners on one full feature matrix; OOF GroupKFold; Ridge/OLS meta cross-fitted then refit (`:214-278`).
- Myopia head: logistic on `[fused_oof, tanh(uv_acc_gap), tanh(uv_font_gap)]`; macro-F1 threshold over `linspace(0.2,0.8,61)` (`:250-268`).
- Split-conformal interval with finite-sample quantile correction; referral by near-threshold/wide/disagreement (`:270-316`).

### Features
- Base: `NEAR+FAR+CTX+GAPS` + configurable `extra_cols` (`:109-118`).
- Fellow-eye: `ff_*` for BASE 8 measurement cols and optional extra ff cols (`:72-76,82-106`).
- Deltas: `own_minus_ff_*` for BASE when `use_deltas=True` (`:76,104-106`).
- Fellow-eye lookup is by `(participant_id, eye)` inside passed DataFrame; missing fellow becomes NaN and is imputed by train medians in `_prepare` (`:82-106,189-200`). No raw-file lookup.

### Learners / hyperparameters
- Default learners: `('ridge','et','xgb','rf','cat')` (`:78,168`).
- Ridge: `StandardScaler + Ridge(alpha=3.0)`.
- ET: `n_estimators=300,min_samples_leaf=1,max_features=0.7`.
- XGB: `n_estimators=300,max_depth=4,lr=0.05,subsample=0.8,colsample=0.8,reg_lambda=5,min_child_weight=1`.
- RF: `n_estimators=200,max_features='sqrt'`.
- CatBoost optional: `iterations=300,depth=4,lr=0.05,l2_leaf_reg=5,random_seed=seed,verbose=False`.
- Supports `hgb` and `xgbh` in `make_learner` but not default.
- Init defaults: `n_splits=5,random_state=42,interval=0.92,learners=ALL_LEARNERS,use_fellow=True,use_deltas=True,extra_cols=(),extra_ff=False,meta_alpha=1.0,meta_kind='ridge',tail_weight=False,band=0.15,referral_width=1.5,disagree_quantile=0.90` (`:168-186`).
- Cutoff imported as `MYOPIA_CUTOFF=-0.50` from `uv_model.py` (`:70`).

### Training/validation
- `fit`: GroupKFold on factorized groups; train-median impute; optional tail weights; OOF expert predictions; cross-fitted meta; myopia head; conformal/referral thresholds (`:214-278`).
- `run_uv_v2.py`: fixed split = first fold of `StratifiedGroupKFold(n_splits=5,shuffle=True,random_state=42)` on `real_participants_processed.csv`, asserted against `data/preprocessed_splits.pkl` and zero overlap (`run_uv_v2.py:100-117`). Model selection by 5x5 repeated GroupKFold on TRAIN only; final test evaluated once; paired bootstrap 10k + Wilcoxon (`:254-336,485-676`). Selected `main_cfg`: raw rt/correct/blur extra cols, `extra_ff=True`, learners `(et,rf,xgb)`, `use_fellow=True,use_deltas=False,meta_alpha=25.0` (`:72-80,488-493`).
- `run_uv_v2_validation.py`: lone-eye, leakage check, AUC sanity, shuffled-label, pooled OOF, pseudo-label ablation; no test tuning (`:1-496`).

### Saved artifact (inspected)
- `models/uv_model_v2.pkl`: `HybridUV2`, 83 features, learners `('et','rf','xgb')`, `meta_kind=ridge`, `meta_alpha=25.0`, `use_fellow=True`, `use_deltas=False`, `extra_ff=True`, `interval=0.92`, `threshold_=0.367213`, `conformal_q_=0.58975`. Feature list includes NEAR/FAR/CTX/GAPS + 60 raw rt/correct/blur extras + ff_* for base+extras. **Note:** artifact file is 8,094,357 bytes, dated 11/20/2026 16:27:33; this is a historical artifact and was not regenerated.

## 3. v3 Integration (`src/train_models_v3.py`)

- v3 evaluates HybridUV2 as additive model on PRIMARY/SENSITIVITY, grouped by participant/content_cluster (`:1-15,360-413,812-838`).
- v3 default `hybrid_defaults()` uses repo-like defaults: learners include cat, `extra_cols=()`, `extra_ff=False`, `meta_alpha=1.0`, `use_fellow=True`, `use_deltas=True`, `interval=0.92` (`:197-202`). This differs from run_uv_v2 selected config.
- **Critical cutoff handling:** v3 sets `MYOPIA_CUTOFF=-0.25` for evaluation and temporarily monkeypatches `uv_model_v2.MYOPIA_CUTOFF` and `uv_model.MYOPIA_CUTOFF` during HybridUV2 fit/predict, then restores (`:56,325-344`). UV1 artifact was not rerun in v3; v3 uses fresh HybridUV2 instances.

## 4. Critical cutoff issue (-0.50 vs -0.25)

| Item | Value | Evidence |
|---|---:|---|
| UV1 code cutoff | -0.50 D | `uv_model.py:65` |
| UV2 code cutoff import | -0.50 D | `uv_model_v2.py:70` imports from uv_model |
| v3 evaluation cutoff | -0.25 D | `train_models_v3.py:56`, monkeypatch `:325-344` |
| PRIMARY cls labels match -0.25 | Yes | Recalculation: y_true== (sphere<=-0.25) for all 291 CV rows |
| PRIMARY cls labels match -0.50 | No | 21 rows differ |

**Impact (recomputed, predictions unchanged, truth relabeled):** HybridUV2 CV accuracy/F1/AUC = 0.948/0.965/0.986 at -0.25 vs 0.897/0.926/0.977 at -0.50. All models drop under -0.50 because predictions were produced/evaluated under -0.25-aligned labels in v3. This is a **label-definition sensitivity**, not proof that UV2's internal -0.50 logic is invalid; it means reported v3 PRIMARY classification metrics are tied to the -0.25 definition.

## 5. Performance difference (verified v3 PRIMARY CV, fold-mean)

- Regression MAE: HybridUV2 0.608 D (best) vs RF 0.644, MLP 0.677, LR 0.689, XGB 0.734, Baseline 1.695.
- Classification: HybridUV2 Acc 0.948/F1 0.965/AUC 0.991; RF 0.949/0.964/0.988; LR 0.948/0.962/0.992. Differences among top models are small.
- Holdout (overlapping subset, not independent): HybridUV2 reg MAE 0.439, cls 1.000/1.000/1.000 ? optimistic and non-independent.

## 6. Key caveats
- UV1 and UV2 historical artifacts were trained under different historical pipelines/splits than current PRIMARY v3 evaluation. Do not compare artifact-file dates/performance as apples-to-apples without rerun under identical protocol.
- `run_uv_v2.py` selected config differs from v3 `hybrid_defaults()`; v3 result is for v3 defaults/cutoff patch, not the exact run_uv_v2 selected artifact.
- No retraining or artifact modification performed.
