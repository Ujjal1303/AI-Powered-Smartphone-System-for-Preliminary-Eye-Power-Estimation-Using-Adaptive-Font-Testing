# PHASE13 Statistical Audit Report

- Generated (UTC): 2026-11-28T16:56:36Z
- Scope: Read-only statistical audit/reconciliation using frozen Phase 3 OOF predictions. No retraining, no artifact/prediction/threshold/data changes.
- Authoritative OOF source: `results/phase3_full_run1/predictions/outer_test_predictions_all.csv` (4074 rows; 291 eyes × 14 model-task outputs; 149 participants; 5 outer folds; split=outer_test).
- Frozen label definition: `myopia = sphere <= -0.50 D` (positive class=1). Regression target: sphere (D).
- Integrity baseline: `C:\Users\User\AppData\Local\Temp\opencode\phase13_baseline.json` (2228 files, pre-run). Final verification recorded in §8.

## 1. Historical Evidence Recovered (Step 1)

| Area | Authoritative / key files | Notes |
|---|---|---|
| Phase 2 protocol freeze | `results/phase2/protocol_freeze.md`, `evaluation_protocol.md`, `training_config.yaml`, `fold_assignment.csv` | Locks -0.50 D cutoff, 149 participants/291 eyes (190 myopia/101 normal @ -0.50D), nested StratifiedGroupKFold 5x5, seed 42, no overlapping holdout as independent validation. |
| Phase 3 full run | `results/phase3_full_run1/predictions/outer_test_predictions_all.csv`, `tables/model_comparison_reg.csv`, `tables/model_comparison_cls.csv`, `tables/paired_uv1_vs_uv2.csv`, `tables/metrics_by_fold_and_pooled.csv`, `reports/final_training_report.md`, `reports/validation_and_leakage_report.md` | Authoritative nested-CV OOF execution. 4074 predictions, 0 dup/fold mismatch/participant overlap, 70/70 artifacts reload-equivalent. |
| Phase 4 audit | `results/phase4_audit/recalculated_metrics/regression_summary.csv`, `classification_summary.csv`, `statistical_audit/uv1_uv2_statistical_reanalysis.csv`, `reports/*.md`, `audit_summary.md` | Independent recalculation matched Phase 3 fold metrics (105/105 within 1e-6). Identified minor issues (R2 instability, p-value method, baseline interpretation, duplicates). |
| Phase 4.1 reconciliation | `results/phase4_1_resolution/corrected_statistical_comparison.xlsx`, `statistical_consistency_report.md`, `fold_vs_pooled_reconciliation.md`, `baseline_interpretation.md`, `duplicate_measurement_investigation.xlsx`, `final_phase4_1_report.md` | Harmonized UV1-vs-UV2 p-value method (zero_method=wilcox, n_nonzero=15 for cls Accuracy); flagged participant-level R2 as NOT SUPPORTED; documented 45 same-participant L/R duplicates. |
| Historical/other | `results/tables/primary_metrics_cv_holdout.csv`, `primary_hybrid_cutoff_differences.csv`, `results/model_audit/uv1_vs_uv2_deep_audit.md`, `results/phase5_deployment/model_selection_report.md` | Historical -0.25D/holdout-era and deployment-selection artifacts; not authoritative for frozen -0.50D Phase 3 CV claims. |

## 2. Recalculated Regression Metrics (Step 2)

Method: sklearn metrics on frozen OOF predictions per fold, then fold mean±std (ddof=1) and pooled OOF. Sample: 291 eyes / 149 participants per model (5 folds). Threshold context -0.50 D; regression target=sphere.

| Model | Aggregation | n_eyes | MAE (D) | RMSE (D) | R² | MedianAE (D) | within ±0.25D | within ±0.50D | within ±1.00D |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline_mean | fold_mean±std | 291 | 1.698311±0.175660 | 2.092717±0.288474 | -0.032676±0.043549 | 1.723816±0.133600 | 0.075693±0.044857 | 0.151392±0.044926 | 0.285125±0.049827 |
| Baseline_mean | pooled_oof | 291 | 1.696836 | 2.105819 | -0.009148 | 1.619957 | 0.075601 | 0.151203 | 0.285223 |
| Linear_Regression | fold_mean±std | 291 | 0.704989±0.073070 | 1.009899±0.127391 | 0.738838±0.110756 | 0.441609±0.086954 | 0.288281±0.054673 | 0.549686±0.059535 | 0.748828±0.043532 |
| Linear_Regression | pooled_oof | 291 | 0.704578 | 1.016242 | 0.764979 | 0.446423 | 0.288660 | 0.549828 | 0.749141 |
| MLP | fold_mean±std | 291 | 0.697469±0.085222 | 1.045597±0.128355 | 0.712361±0.153419 | 0.409590±0.106462 | 0.374922±0.086279 | 0.557177±0.079961 | 0.756258±0.030502 |
| MLP | pooled_oof | 291 | 0.697862 | 1.052147 | 0.748078 | 0.414336 | 0.374570 | 0.556701 | 0.756014 |
| Random_Forest | fold_mean±std | 291 | 0.649720±0.030271 | 0.993597±0.039724 | 0.756252±0.073565 | 0.398746±0.102951 | 0.385502±0.072461 | 0.560446±0.072178 | 0.786938±0.035668 |
| Random_Forest | pooled_oof | 291 | 0.649678 | 0.993806 | 0.775242 | 0.402500 | 0.384880 | 0.560137 | 0.786942 |
| UV1 | fold_mean±std | 291 | 0.662996±0.056195 | 1.006374±0.112748 | 0.742793±0.107212 | 0.371129±0.138897 | 0.415481±0.076269 | 0.560214±0.098161 | 0.766131±0.037035 |
| UV1 | pooled_oof | 291 | 0.662668 | 1.010941 | 0.767424 | 0.334254 | 0.415808 | 0.560137 | 0.766323 |
| UV2 | fold_mean±std | 291 | 0.634819±0.050005 | 0.978869±0.106850 | 0.758259±0.092651 | 0.372585±0.134906 | 0.405958±0.086504 | 0.577629±0.061839 | 0.779747±0.047760 |
| UV2 | pooled_oof | 291 | 0.634666 | 0.983135 | 0.780042 | 0.383805 | 0.405498 | 0.577320 | 0.780069 |
| XGBoost | fold_mean±std | 291 | 0.764830±0.132614 | 1.200319±0.189611 | 0.652155±0.095806 | 0.409001±0.176308 | 0.416184±0.036062 | 0.550510±0.090375 | 0.721826±0.047582 |
| XGBoost | pooled_oof | 291 | 0.765256 | 1.212298 | 0.665550 | 0.362591 | 0.415808 | 0.549828 | 0.721649 |

**Verified UV1/UV2 regression (fold mean±std, primary):** UV1 MAE 0.662996±0.056195 D, RMSE 1.006374±0.112748 D, R² 0.742793±0.107212, MedAE 0.682223±0.049318 D, within±0.25D 0.415481±0.070356, within±0.50D 0.560214±0.065093, within±1.00D 0.766131±0.054343. UV2 MAE 0.634819±0.050005 D, RMSE 0.978869±0.106850 D, R² 0.758259±0.092651, MedAE 0.372585±0.134906 D, within±0.25D 0.405958±0.086504, within±0.50D 0.577629±0.061839, within±1.00D 0.779747±0.047760. (n=291 eyes, 149 participants, 5 folds, source `results/phase3_full_run1/predictions/outer_test_predictions_all.csv`).

## 3. Recalculated Classification Metrics (Step 2)

Method: sklearn metrics on frozen OOF predictions; positive class=myopia (1, sphere<=-0.50D); confusion matrix orientation [[TN,FP],[FN,TP]] labels [0,1]. Sample: 291 eyes / 149 participants per model.

| Model | Aggregation | n_eyes | Accuracy | Precision | Sensitivity | Specificity | F1 | ROC-AUC | PR-AUC | Brier | TN/FP/FN/TP |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Baseline_majority | fold_mean±std | 291 | 0.653027±0.037284 | 0.653027±0.037284 | 1.000000±0.000000 | 0.000000±0.000000 | 0.789598±0.027764 | 0.500000±0.000000 | 0.653027±0.037284 | 0.346973±0.037284 | 0/20/0/38 (fold means) |
| Baseline_majority | pooled_oof | 291 | 0.652921 | 0.652921 | 1.000000 | 0.000000 | 0.790021 | 0.500000 | 0.652921 | 0.347079 | 0/101/0/190 |
| Logistic_Regression | fold_mean±std | 291 | 0.883393±0.040122 | 0.940173±0.056354 | 0.877919±0.043658 | 0.891111±0.112533 | 0.906913±0.035602 | 0.973054±0.016084 | 0.985958±0.007908 | 0.073216±0.020733 | 18/2/4/33 (fold means) |
| Logistic_Regression | pooled_oof | 291 | 0.883162 | 0.938202 | 0.878947 | 0.891089 | 0.907609 | 0.972329 | 0.984864 | 0.073271 | 90/11/23/167 |
| MLP | fold_mean±std | 291 | 0.876735±0.060692 | 0.925699±0.061548 | 0.883730±0.057185 | 0.858421±0.128546 | 0.903158±0.047711 | 0.961155±0.021349 | 0.979697±0.011685 | 0.086774±0.029528 | 17/2/4/33 (fold means) |
| MLP | pooled_oof | 291 | 0.876289 | 0.923077 | 0.884211 | 0.861386 | 0.903226 | 0.962272 | 0.979501 | 0.087024 | 87/14/22/168 |
| Random_Forest | fold_mean±std | 291 | 0.917705±0.032804 | 0.925261±0.035992 | 0.953947±0.046371 | 0.849532±0.085391 | 0.938360±0.022616 | 0.971100±0.010450 | 0.983312±0.005068 | 0.061253±0.018280 | 17/3/1/36 (fold means) |
| Random_Forest | pooled_oof | 291 | 0.917526 | 0.923469 | 0.952632 | 0.851485 | 0.937824 | 0.971548 | 0.983034 | 0.061350 | 86/15/9/181 |
| UV1 | fold_mean±std | 291 | 0.917586±0.030556 | 0.954046±0.052632 | 0.920731±0.032744 | 0.909444±0.116495 | 0.935894±0.022792 | 0.978327±0.011632 | 0.988522±0.005505 | 0.065295±0.015452 | 18/1/3/35 (fold means) |
| UV1 | pooled_oof | 291 | 0.917526 | 0.951087 | 0.921053 | 0.910891 | 0.935829 | 0.974831 | 0.984576 | 0.065412 | 92/9/15/175 |
| UV2 | fold_mean±std | 291 | 0.917467±0.033221 | 0.952086±0.063156 | 0.925588±0.029858 | 0.895556±0.162892 | 0.936888±0.020492 | 0.981996±0.010635 | 0.990283±0.005756 | 0.058168±0.014806 | 18/2/2/35 (fold means) |
| UV2 | pooled_oof | 291 | 0.917526 | 0.946237 | 0.926316 | 0.900990 | 0.936170 | 0.978166 | 0.987420 | 0.058156 | 91/10/14/176 |
| XGBoost | fold_mean±std | 291 | 0.907418±0.037499 | 0.924632±0.044330 | 0.937828±0.038079 | 0.848947±0.109983 | 0.930248±0.025770 | 0.974432±0.004640 | 0.986591±0.001351 | 0.074333±0.025146 | 17/3/2/35 (fold means) |
| XGBoost | pooled_oof | 291 | 0.907216 | 0.922280 | 0.936842 | 0.851485 | 0.929504 | 0.974049 | 0.985639 | 0.074516 | 86/15/12/178 |

**Verified classification highlights (fold mean±std, primary):** UV1 Acc 0.917586±0.030556, F1 0.935894±0.022792, ROC-AUC 0.978327±0.011632, PR-AUC 0.988522±0.005505, Brier 0.065295±0.015452. UV2 Acc 0.917467±0.033221, F1 0.936888±0.020492, ROC-AUC 0.981996±0.010635, PR-AUC 0.990283±0.005756, Brier 0.058168±0.014806. Random Forest Acc 0.917705±0.032804, F1 0.938360±0.022616, ROC-AUC 0.971100±0.010450, PR-AUC 0.983312±0.005068, Brier 0.061253±0.018280. Baseline_majority is constant-positive prevalence baseline (pooled TN/FP/FN/TP=0/101/0/190; PR-AUC=prevalence 0.652921, not discrimination).

## 4. UV1 vs UV2 Statistical Comparisons (Step 3)

Method: participant-level paired metrics (n=149 participants unless noted), mean diff = UV1−UV2; bootstrap 95% CI on mean diff (5000 resamples, seed=42); Wilcoxon signed-rank two-sided, zero_method='wilcox', SciPy. Source: `results/phase3_full_run1/predictions/outer_test_predictions_all.csv`.

| Task | Metric | n | n_nonzero | UV1 mean | UV2 mean | diff UV1-UV2 | 95% CI | Wilcoxon W | p (two-sided) | Cohen d | Favors | Note |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| regression | MAE | 149 | 149 | 0.659231 | 0.642673 | 0.016558 | [-0.037105,0.067647] | 4781.000 | 0.126414 | 0.050877 | UV2 |  |
| regression | RMSE | 149 | 149 | 0.693298 | 0.657345 | 0.035954 | [-0.019305,0.090195] | 4236.000 | 0.010430 | 0.105445 | UV2 |  |
| regression | R2 | 47 | 47 | -147.044347 | -97.674229 | -49.370118 | [-124.059260,-1.348092] | 394.000 | 0.072663 | -0.213229 | UV2 | Participant-level R2 unstable/undefined when SS_tot==0 for n_eyes<=2; exclude from inferential claims. |
| regression | MedianAE | 149 | 149 | 0.659231 | 0.642673 | 0.016558 | [-0.037105,0.067647] | 4781.000 | 0.126414 | 0.050877 | UV2 |  |
| regression | within_0.25D | 149 | 37 | 0.416107 | 0.402685 | 0.013423 | [-0.047064,0.073826] | 339.000 | 0.845267 | 0.036090 | UV1 |  |
| regression | within_0.50D | 149 | 39 | 0.567114 | 0.577181 | -0.010067 | [-0.067114,0.046980] | 363.500 | 0.698783 | -0.028295 | UV2 |  |
| regression | within_1.00D | 149 | 23 | 0.768456 | 0.781879 | -0.013423 | [-0.053691,0.026846] | 122.000 | 0.605083 | -0.053055 | UV2 |  |
| classification | Accuracy | 149 | 15 | 0.916107 | 0.916107 | 0.000000 | [-0.033557,0.033557] | 59.500 | 0.975892 | 0.000000 | tie/no_difference |  |
| classification | Precision | 96 | 0 | 0.953125 | 0.953125 | 0.000000 | [0.000000,0.000000] | NA | 1.000000 | NA | tie/no_difference |  |
| classification | Sensitivity | 99 | 11 | 0.909091 | 0.914141 | -0.005051 | [-0.045455,0.035354] | 31.000 | 0.849692 | -0.024260 | UV2 |  |
| classification | Specificity | 53 | 4 | 0.905660 | 0.896226 | 0.009434 | [-0.047170,0.056604] | 4.000 | 0.705457 | 0.051495 | UV1 |  |
| classification | F1 | 103 | 11 | 0.883495 | 0.883495 | 0.000000 | [-0.032362,0.038835] | 30.000 | 0.780480 | 0.000000 | tie/no_difference |  |
| classification | ROC_AUC | 0 | 0 | NA | NA | NA | [NA,NA] | NA | 1.000000 | NA | UV1 | Per-participant ROC_AUC/PR_AUC undefined (n_eyes<=2); not testable by participant-level Wilcoxon. |
| classification | PR_AUC | 0 | 0 | NA | NA | NA | [NA,NA] | NA | 1.000000 | NA | UV1 | Per-participant ROC_AUC/PR_AUC undefined (n_eyes<=2); not testable by participant-level Wilcoxon. |
| classification | Brier | 149 | 149 | 0.066049 | 0.059668 | 0.006381 | [-0.002845,0.016034] | 3402.000 | 0.000034 | 0.107394 | UV2 |  |

**Interpretation:** No statistically significant UV1-vs-UV2 superiority for primary MAE (p=0.126414) or Accuracy (p=0.975892, 15 nonzero diffs). RMSE favors UV2 (p=0.010430) and Brier favors UV2 (p=0.000034) as supporting paired comparisons; report with multiple-comparison caution. Participant-level R2 and per-participant ROC-AUC/PR-AUC are not valid for this paired inferential use.

## 5. Historical Discrepancy Investigation (Step 4)

See `statistical_discrepancy_register.md` (11 items, each with original value, source, recalculation, explanation, impact). Key issues: fold-mean vs pooled OOF labeling (D13-01); Phase 4/5 prose numeric inconsistencies vs frozen OOF tables (D13-02/03/10); UV1-vs-UV2 p-value method/tie handling (D13-04); participant-level R2 instability (D13-05); Baseline_majority prevalence caveat (D13-06); -0.25 vs -0.50 cutoff separation (D13-07); overlapping holdout non-independence (D13-08); duplicate same-participant L/R records (D13-09); per-participant AUC not testable (D13-11).

## 6. Consolidated Model Comparison (Step 5)

### Regression (CV OOF, -0.50D protocol context)
| Model | MAE fold_mean±std | RMSE | R² | within±0.50D | within±1.00D | Pooled MAE | Pooled R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| UV1 | 0.662996±0.056195 | 1.006374±0.112748 | 0.742793±0.107212 | 0.560214±0.098161 | 0.766131±0.037035 | 0.662668 | 0.767424 |
| UV2 | 0.634819±0.050005 | 0.978869±0.106850 | 0.758259±0.092651 | 0.577629±0.061839 | 0.779747±0.047760 | 0.634666 | 0.780042 |
| Random_Forest | 0.649720±0.030271 | 0.993597±0.039724 | 0.756252±0.073565 | 0.560446±0.072178 | 0.786938±0.035668 | 0.649678 | 0.775242 |
| Linear_Regression | 0.704989±0.073070 | 1.009899±0.127391 | 0.738838±0.110756 | 0.549686±0.059535 | 0.748828±0.043532 | 0.704578 | 0.764979 |
| MLP | 0.697469±0.085222 | 1.045597±0.128355 | 0.712361±0.153419 | 0.557177±0.079961 | 0.756258±0.030502 | 0.697862 | 0.748078 |
| XGBoost | 0.764830±0.132614 | 1.200319±0.189611 | 0.652155±0.095806 | 0.550510±0.090375 | 0.721826±0.047582 | 0.765256 | 0.665550 |
| Baseline_mean | 1.698311±0.175660 | 2.092717±0.288474 | -0.032676±0.043549 | 0.151392±0.044926 | 0.285125±0.049827 | 1.696836 | -0.009148 |

### Classification (CV OOF, -0.50D, myopia positive)
| Model | Acc fold_mean±std | F1 | ROC-AUC | PR-AUC | Brier | Sens/Spec | Pooled CM TN/FP/FN/TP |
|---|---:|---:|---:|---:|---:|---:|---|
| UV1 | 0.917586±0.030556 | 0.935894±0.022792 | 0.978327±0.011632 | 0.988522±0.005505 | 0.065295±0.015452 | 0.920731/0.909444 | 92/9/15/175 |
| UV2 | 0.917467±0.033221 | 0.936888±0.020492 | 0.981996±0.010635 | 0.990283±0.005756 | 0.058168±0.014806 | 0.925588/0.895556 | 91/10/14/176 |
| Random_Forest | 0.917705±0.032804 | 0.938360±0.022616 | 0.971100±0.010450 | 0.983312±0.005068 | 0.061253±0.018280 | 0.953947/0.849532 | 86/15/9/181 |
| Logistic_Regression | 0.883393±0.040122 | 0.906913±0.035602 | 0.973054±0.016084 | 0.985958±0.007908 | 0.073216±0.020733 | 0.877919/0.891111 | 90/11/23/167 |
| MLP | 0.876735±0.060692 | 0.903158±0.047711 | 0.961155±0.021349 | 0.979697±0.011685 | 0.086774±0.029528 | 0.883730/0.858421 | 87/14/22/168 |
| XGBoost | 0.907418±0.037499 | 0.930248±0.025770 | 0.974432±0.004640 | 0.986591±0.001351 | 0.074333±0.025146 | 0.937828/0.848947 | 86/15/12/178 |
| Baseline_majority | 0.653027±0.037284 | 0.789598±0.027764 | 0.500000±0.000000 | 0.653027±0.037284 | 0.346973±0.037284 | 1.000000/0.000000 | 0/101/0/190 |

### Internal validation vs deployment reproducibility
- **Internal CV OOF:** verified above from frozen Phase 3 predictions (nested 5×5 participant-grouped CV; 149 participants/291 eyes; not external validation).
- **Deployment inference reproducibility:** Phase 12 confirmed 23/23 deployment inference tests reproduced (max abs diff 0.0) and 70/70 fold-model groups reproduced; this is software/artifact reproducibility, **not clinical validation**.
- **Clinical validation:** NOT FOUND / not performed. No prospective clinical validation claim is supported.

## 7. Validity for Final Paper

### Remains valid (with labeling)
- Phase 3 frozen OOF predictions and fold assignments as authoritative CV evidence (source-verified by Phase 12 reproduction and Phase 13 recalculation).
- Phase 3/4 recalculated fold-mean and pooled OOF metrics when labeled by aggregation and cutoff -0.50D.
- UV1-vs-UV2 non-significant MAE/Accuracy conclusion; RMSE/Brier differences reported as supporting paired comparisons with method caveats.
- Leakage/integrity conclusions: no participant overlap, train-only preprocessing, UV2 fellow-eye same-split only, 45 same-participant L/R duplicates documented (not cross-participant leakage).

### Needs correction before final paper
- Replace Phase 4 audit summary / Phase 5 model selection prose metric values that conflict with frozen OOF recalculation (D13-02, D13-03, D13-10).
- Label every metric as fold-mean±SD or pooled OOF; do not mix.
- Report Wilcoxon zero_method, alternative, n, n_nonzero; do not cite p=1.0 for cls Accuracy without method.
- Remove participant-level paired R2 from inferential claims (unstable/undefined).
- Keep Baseline_majority PR-AUC/Sensitivity caveat (prevalence/constant-positive).
- Do not present historical overlapping holdout or deployment regression tests as clinical/external validation.
- Keep -0.25D historical metrics clearly labeled as historical/non-primary; primary claims use -0.50D.

## 8. Integrity Verification

- Baseline: `C:\Users\User\AppData\Local\Temp\opencode\phase13_baseline.json` (2228 files, SHA-256, excludes .venv/browser_artifacts/.git/__pycache__).
- Post-run verification (SHA-256, same excludes): baseline=2228, current=2233, added=5, removed=0, modified=0. Added exactly the 5 expected Phase 13 deliverables.
- No retraining, no model artifact changes, no OOF prediction changes, no threshold changes, no previous phase deliverables modified.

## 9. Deliverables

| Deliverable | Exact path |
|---|---|
| Report | `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\PHASE13_STATISTICAL_AUDIT_REPORT.md` |
| Regression metrics | `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\recalculated_regression_metrics.csv` |
| Classification metrics | `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\recalculated_classification_metrics.csv` |
| UV1 vs UV2 comparison | `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\uv1_uv2_statistical_comparison.csv` |
| Discrepancy register | `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\statistical_discrepancy_register.md` |
