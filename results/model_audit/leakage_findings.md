# Leakage and Validation Audit

**Status:** Verified from code and prediction artifacts. No retraining/changes made.

## Summary
| Check | Status | Evidence | Risk |
|---|---|---|---|
| Participant-level grouping in v3 CV | Pass (code) | `StratifiedGroupKFold(...).split(df, strat, groups)` with `groups=df[group_col]`; asserts no participant overlap per fold (`train_models_v3.py:368-393`) | Low |
| Both eyes same fold | Pass (by group key) | Group key is participant/content_cluster; same participant rows travel together | Low/Med if group key wrong |
| Holdout independent from CV | **Fail** | All 30 holdout participants overlap 149 CV participants for every model/task (`primary_per_participant_predictions.csv` analysis) | **High** |
| Preprocessing fit on train only | Pass (code) | `fit_transforms` per fold/holdout in v3; `preprocess.py:72-112` fits imputer/clip bounds/scaler on train | Low |
| Fellow-eye leakage (UV2) | Pass with assumptions | `build_v2_features` uses passed df `(participant_id,eye)` lookup only; no raw-file lookup, no fellow power/label/diagnosis (`uv_model_v2.py:82-106`, `train_models_v3.py:221-226`) | Med |
| Feature-target leakage | Pass (static check) | v3 asserts no forbidden feature names and hybrid prep excludes target/label/diagnosis/power (`train_models_v3.py:99-101,221-226`) | Med |
| Duplicate-content handling | Pass for PRIMARY | PRIMARY excludes cross-ID 46-col measurement duplicates; SENSITIVITY groups by content_cluster (`build_dataset.py`, audit reports) | Med |
| Cutoff consistency | **Issue** | UV1/UV2 code default -0.50D; v3 evaluation monkeypatches to -0.25D (`train_models_v3.py:56,325-344`) | **High for interpretation** |
| Hyperparameter tuning leakage | Partial risk (historical UV2 runner) | run_uv_v2 selected config by 5x5 CV on train only and evaluated once on fixed test (`run_uv_v2.py:485-676`), but fixed test was inspected during diagnosis (disclosed in UV_V2_REPORT). v3 uses fixed defaults, no tuning. | Med |
| Selection/tuning in v3 | Pass (stated) | v3 fixed hyperparams, no tuning on CV/holdout (`train_models_v3.py:1-15`) | Low |

## 1. GroupKFold / StratifiedGroupKFold
- v3 uses `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)` where `SEED` from config (42). Strata: regression power bins `0|-0.25..-2|-2..-4|<-4`; classification `label` (`train_models_v3.py:52-58,120-126,368-377`).
- For each fold, v3 asserts `set(df_tr.participant_id) & set(df_te.participant_id)` is empty (`:391-393`). This prevents same participant in train/test of a fold.

## 2. Both eyes in same fold
- Group column is `participant_id` for PRIMARY and `content_cluster_id` for SENSITIVITY (`run_analysis` in `train_models_v3.py:812-838`). Because split uses that group, both eyes of the same participant (same participant_id) remain in same fold.
- Risk: if any participant has inconsistent IDs across files, grouping fails; dataset build/audit should be the guard.

## 3. Holdout participant overlap (critical)
- `primary_per_participant_predictions.csv` contains CV folds 1-5 and `holdout` for 149 participants total.
- For **every** model/task, holdout has 30 participants, CV has 149 participants, overlap is **30**. Therefore holdout is a subset drawn from the same 149-participant CV universe.
- **Implication:** The reported holdout is not an independent external validation cohort. It can be used as an internal diagnostic split, but it may overestimate generalization because participants are from the same collected/labeled/studied pool and model development context; also overlap means the same individuals appear in CV OOF evaluation.
- **Required reporting language:** "internal grouped holdout (non-independent; overlaps CV participant universe)" unless replaced.

## 4. Independent validation strategy (recommended)
1. **Prospective participant cohort**: recruit new participants after protocol freeze; collect with same/validated acquisition; no reuse in training/tuning.
2. **Temporal holdout**: lock data before a cutoff date as train/dev; use later-collected participants as true holdout.
3. **Site/device/operator holdout**: if multi-site/device data exists, hold out entire site/device.
4. **Nested participant-level CV**: outer GroupKFold for estimation; inner CV for tuning/selection only; no outer-fold leakage.
5. **Registration**: predefine primary metric, cutoff, feature set, and exclusion rules before evaluation.

## 5. Fellow-eye features
- UV2 builds fellow-eye features from the passed df only; for each row, looks up opposite eye by `(participant_id,eye)` (`uv_model_v2.py:82-106`). In v3, `prepare_hybrid_df` keeps only participant_id, eye, FEATURE_COLS (`train_models_v3.py:221-226`).
- Safety condition: all rows from same participant must be in same split. v3 GroupKFold by participant satisfies this for PRIMARY.
- Remaining risk: fellow-eye features encode same-participant correlation; lone-eye deployment degrades (documented in UV2 validation). Not leakage, but deployment-distribution shift.

## 6. Feature-target leakage
- Static code audit: `assert_no_forbidden_features` blocks `sphere,power,label,participant,group,diagnosis,folder,content` in feature names (`train_models_v3.py:99-101`). Hybrid prep drops target/label/diagnosis/power.
- `cs_factor` and `A_max` are deterministic age formulas in build/load (`build_dataset`/`load_real_data.py` compute from age) - correlated/redundant, not target leakage.
- Historical UV2 runner excluded `structural_sphere/disambig_*` for leakage (`run_uv_v2.py:417-421`).

## 7. Imputer/scaler/feature selection/tuning
- v3: per fold/holdout `fit_transforms(Xtr_raw, FEATURE_COLS)` fits median imputer, 3-sigma clip bounds for latency slopes, StandardScaler on train only (`preprocess.py:72-112`).
- No feature selection in v3; fixed FEATURE_COLS. UV2 has internal train-median imputation in fit.
- No hyperparameter tuning in v3. Historical run_uv_v2 did train-only CV model selection; fixed test used once but diagnosis inspected fixed split (disclosed).

## 8. Duplicate-content clusters
- PRIMARY excludes cross-ID identical 46-col measurement-content clusters (audit/build rules). SENSITIVITY includes but groups by content cluster. This reduces copy/leakage risk but excludes ambiguous real records from PRIMARY; quarantined per A+C policy.

## 9. Cutoff consistency
- UV1: `MYOPIA_CUTOFF=-0.50`. UV2 imports -0.50. v3 evaluates with -0.25 and monkeypatches both modules during HybridUV2 fit. Reported v3 classification labels match -0.25, not -0.50 (21/291 CV rows differ). Any UV1 vs UV2 comparison must state cutoff definition.
