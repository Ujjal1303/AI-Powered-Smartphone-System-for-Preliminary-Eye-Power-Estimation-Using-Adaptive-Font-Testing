# Phase 2 Protocol Freeze ? VisionScreen

**Status:** PREPARED, NOT EXECUTED. No model training/tuning performed. No existing data/models/results overwritten.

## 1. Locked Clinical Classification Definition
- **MYOPIA_CUTOFF = -0.50 D** (operational, locked for Phase 2).
- **Myopia:** `sphere <= -0.50 D`
- **Normal:** `sphere > -0.50 D and < +0.50 D`
- **Hyperopia:** `sphere >= +0.50 D` (outside current research scope)

Applied consistently to UV1, UV2, and all baseline classifiers. Historical -0.25 D results remain preserved as historical/sensitivity only; they are not replaced.

### -0.25 D vs -0.50 D cutoff-sensitive records (MAX_VALID_INDEPENDENT / PRIMARY)
21/291 eye records change label from myopia@-0.25 to normal@-0.50 (all spheres in (-0.50,-0.25], specifically -0.25 except one -0.35):

| participant_id | eye | sphere | label@-0.25 | label@-0.50 | outer_fold |
|---:|---|---:|---|---|---:|
| 16 | left/right | -0.25 | myopia | normal | 3 |
| 49 | left/right | -0.25 | myopia | normal | 2 |
| 87 | left | -0.35 | myopia | normal | 5 |
| 248 | left/right | -0.25 | myopia | normal | 3 |
| 249 | left/right | -0.25 | myopia | normal | 2 |
| 263 | right | -0.25 | myopia | normal | 4 |
| 305 | left/right | -0.25 | myopia | normal | 3 |
| 311 | left | -0.25 | myopia | normal | 5 |
| 372 | left/right | -0.25 | myopia | normal | 5 |
| 379 | left/right | -0.25 | myopia | normal | 3 |
| 380 | left/right | -0.25 | myopia | normal | 1 |
| 390 | left/right | -0.25 | myopia | normal | 1 |

Impact: MAX_VALID_INDEPENDENT class distribution changes from 211 myopia/80 normal (@-0.25) to **190 myopia/101 normal (@-0.50)**. All model comparisons in Phase 2 must use -0.50.

## 2. Frozen Targets
### Regression
- Target: `sphere` (eye-specific clinical sphere power, diopters).
- Right eye uses OD clinical sphere; left eye uses OS clinical sphere. Each row is one eye with its own features and own target.

### Classification
- Target: `label_m050` derived only from `sphere` using locked -0.50 D rule.
- Classes: Myopia vs Normal. Hyperopia out of scope; conflicting/quarantined/ambiguous records excluded by A+C.

### Leakage rule
`sphere`, diagnosis, labels, power fields, and provenance columns are never model input features. Fellow-eye features may use only fellow-eye measurements available in the same permitted split data, never fellow-eye labels/sphere/diagnosis.

## 3. Dataset
- **Primary training/evaluation dataset:** `MAX_VALID_INDEPENDENT` (conservative A+C): 149 participants, 291 eyes, 190 myopia / 101 normal at -0.50 D.
- **Preserved for comparison only:** PRIMARY, SENSITIVITY, SENS_B.
- **Excluded/quarantined:** ambiguous cross-ID identical-measurement clusters (C), confirmed duplicates/copies (A), same-(id,eye) different-content conflicts, both-folder different-content whole-ID conflicts, Excel duplicate/conflicting IDs (213,214,215,242,353), out-of-scope diagnoses, missing/unparseable sphere, invalid power/range, unreadable/feature-incomplete CSV, uncertain identity.
- Grouping: `participant_id`; both eyes of same participant always in same fold.

## 4. Fair Model Comparison
Models: UV1 Hybrid, UV2 Hybrid, Random Forest, XGBoost, Linear Regression, MLP (if technically compatible).

Identical across models: dataset inclusion, participant groups, -0.50 target definition, outer folds, metrics, preprocessing rules, leakage guards. UV1/UV2 original architectures preserved; no artificial simplification. UV2 fellow-eye features documented and constructed only from same-split permitted data.

## 5. Evaluation Strategy
- **Nested participant-level CV**. Outer: 5-fold StratifiedGroupKFold, shuffle=True, random_state=42, group=participant_id, stratify participant myopia/normal at -0.50.
- Inner: 5-fold StratifiedGroupKFold within outer-train participants only, for hyperparameter selection/model selection if executed later.
- No old overlapping holdout as independent test. External validation requires separate prospective participant cohort.
- Preprocessing/feature selection/hyperparameter selection fit only on training partition.

## 6. Required Metrics
Regression: MAE, RMSE, R2, median absolute error, within ?0.25 D, within ?0.50 D, fold mean?std, participant-level bootstrap CI.
Classification: Accuracy, Precision, Recall, F1, Sensitivity, Specificity, ROC-AUC, PR-AUC, Brier, confusion matrix, participant-level bootstrap CI.

## 7. UV1 vs UV2 Specific Investigation
Same cutoff (-0.50), same folds, same targets, same preprocessing, same protocol. Paired participant-level statistical comparisons (e.g., Wilcoxon/bootstrap on per-participant errors). No superiority claim from historical -0.25 or old holdout results.

## 8. Reproducibility & Restrictions
No training/tuning executed. No raw/processed/model/result/figure overwrite. No UV1/UV2 architecture change. All outputs in `results/phase2`.
