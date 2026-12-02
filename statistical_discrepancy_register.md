# Statistical Discrepancy Register

Phase 13 read-only audit. All recalculations use frozen OOF predictions: `results/phase3_full_run1/predictions/outer_test_predictions_all.csv` (4074 rows, 291 eyes, 149 participants, 5 outer folds, cutoff -0.50 D, positive class myopia=1). No retraining, no artifact/prediction/threshold changes.

| ID | Area | Status |
|---|---|---|
| D13-01 | Fold-mean vs pooled OOF reporting | CONFIRMED - reporting rule required |
| D13-02 | UV2 regression MAE inconsistency in Phase 4/5 prose | DISCREPANCY - historical prose incorrect |
| D13-03 | RF classification summary inconsistency in Phase 4/5 prose | DISCREPANCY - historical prose/report values inconsistent |
| D13-04 | UV1 vs UV2 classification Accuracy p-value reporting | CONFIRMED - method/reporting clarification needed |
| D13-05 | Participant-level paired R2 instability | CONFIRMED - exclude from inference |
| D13-06 | Baseline_majority prevalence/PR-AUC interpretation | CONFIRMED - interpretation caveat required |
| D13-07 | Historical -0.25 D vs frozen -0.50 D cutoff | CONFIRMED - cutoff separation required |
| D13-08 | Historical overlapping holdout in primary_metrics_cv_holdout.csv | CONFIRMED - exclude as validation evidence |
| D13-09 | Duplicate same-participant left/right identical rows | CONFIRMED - limitation disclosure |
| D13-10 | Phase 5 deployment report vs frozen OOF metrics | DISCREPANCY - requires paper correction |
| D13-11 | Per-participant ROC_AUC/PR_AUC not testable by participant-level Wilcoxon | CONFIRMED - method limitation |

## D13-01 — Fold-mean vs pooled OOF reporting

- **Status:** CONFIRMED - reporting rule required
- **Original/historical value:** Phase 3 reports both fold mean±std and pooled outer-test in metrics_by_fold_and_pooled.csv; Phase 4.1 flagged inconsistent aggregation.
- **Historical source:** results/phase3_full_run1/tables/metrics_by_fold_and_pooled.csv; results/phase4_1_resolution/fold_vs_pooled_reconciliation.md
- **Independent recalculated value:** Recalculated fold_mean/fold_std and pooled_oof separately for all 7 reg and 7 cls models from frozen OOF predictions (291 rows/model-task). Values match Phase 3/4 summaries to <=1e-12.
- **Recalculated source:** recalculated_regression_metrics.csv; recalculated_classification_metrics.csv; source=results/phase3_full_run1/predictions/outer_test_predictions_all.csv
- **Explanation:** Both aggregations are valid but answer different questions. Fold-mean±std (primary) reflects cross-fold variability; pooled OOF reflects aggregate OOF performance and can differ (notably R2).
- **Impact on paper:** Paper must label every reported metric as fold-mean±SD or pooled OOF and not mix them; use fold-mean as primary unless explicitly justified.

## D13-02 — UV2 regression MAE inconsistency in Phase 4/5 prose

- **Status:** DISCREPANCY - historical prose incorrect
- **Original/historical value:** Phase 4 audit summary/comprehensive report prose states best reg MAE UV2 0.6114±0.0835 D; Phase 5 model selection report states UV2 MAE 0.6114±0.0835 D, RMSE 0.9789±0.1693, R2 0.7770±0.0431, within±0.50D 0.6735±0.0883.
- **Historical source:** results/phase4_audit/audit_summary.md; results/phase4_audit/reports/comprehensive_audit_report.md; results/phase5_deployment/model_selection_report.md
- **Independent recalculated value:** Frozen-OOF recalculation: UV2 MAE fold_mean 0.634819±0.050005, pooled 0.634666; RMSE 0.978869±0.106850 (pooled 0.983135); R2 0.758259±0.092651 (pooled 0.780042); within_0.50D 0.577629±0.061839 (pooled 0.577320). Matches Phase 3 model_comparison_reg.csv and Phase 4 recalculated regression_summary.csv exactly.
- **Recalculated source:** recalculated_regression_metrics.csv; results/phase3_full_run1/tables/model_comparison_reg.csv; results/phase4_audit/recalculated_metrics/regression_summary.csv
- **Explanation:** Phase 4 audit prose and Phase 5 selection report contain inconsistent UV2 regression summary numbers not supported by frozen OOF recalculation. Phase 4 recalculated tables themselves are correct.
- **Impact on paper:** Correct Phase 4/5 prose/table citations before final paper; do not cite 0.6114±0.0835 for Phase 3 UV2 MAE.

## D13-03 — RF classification summary inconsistency in Phase 4/5 prose

- **Status:** DISCREPANCY - historical prose/report values inconsistent
- **Original/historical value:** Phase 4 audit summary states best cls F1 RF 0.9378±0.0241, ROC-AUC UV2 0.9791±0.0088; Phase 5 reports RF F1 0.9378±0.0241, Acc 0.9175±0.0334, ROC-AUC 0.9732±0.0125, PR-AUC 0.9865±0.0061, Brier 0.0634±0.0152.
- **Historical source:** results/phase4_audit/audit_summary.md; results/phase5_deployment/model_selection_report.md
- **Independent recalculated value:** Recalculated RF fold_mean: Acc 0.917705±0.032804, F1 0.938360±0.022616, ROC_AUC 0.971100±0.010450, PR_AUC 0.983312±0.005068, Brier 0.061253±0.018280. UV2 fold_mean ROC_AUC 0.981313±0.010662. Pooled RF F1 0.937824, ROC_AUC 0.971548.
- **Recalculated source:** recalculated_classification_metrics.csv; results/phase3_full_run1/tables/model_comparison_cls.csv; results/phase4_audit/recalculated_metrics/classification_summary.csv
- **Explanation:** Small numeric discrepancies in Phase 4/5 prose vs frozen OOF recalculation; Phase 3/4 recalculated tables are authoritative.
- **Impact on paper:** Use recalculated/Phase 3 table values in paper; flag Phase 5 report values as inconsistent with frozen OOF.

## D13-04 — UV1 vs UV2 classification Accuracy p-value reporting

- **Status:** CONFIRMED - method/reporting clarification needed
- **Original/historical value:** Phase 3 paired_uv1_vs_uv2.csv reports cls Accuracy wilcoxon_p=0.975892 with diff 0, n=149. Phase 4.1 notes Phase 3 reported p=1.0 in some text and harmonizes to 0.975892 (15 nonzero diffs, zero_method=wilcox).
- **Historical source:** results/phase3_full_run1/tables/paired_uv1_vs_uv2.csv; results/phase4_1_resolution/corrected_statistical_comparison.xlsx; results/phase4_1_resolution/statistical_consistency_report.md
- **Independent recalculated value:** Recalculated participant-level paired Accuracy: n=149, n_nonzero=15, mean_diff 0.0, CI [-0.030285,0.033557], Wilcoxon stat 59.5, p=0.975892, zero_method=wilcox, two-sided. Matches Phase 3 CSV and Phase 4.1 corrected value.
- **Recalculated source:** uv1_uv2_statistical_comparison.csv
- **Explanation:** Different zero/tie handling can produce p=1.0 vs 0.975892; conclusion unchanged (not significant). The p=1.0 text mention is a reporting inconsistency; the CSV value 0.975892 is correct under SciPy default.
- **Impact on paper:** Report Wilcoxon method, zero_method, n, and n_nonzero_differences; do not report p=1.0 without method.

## D13-05 — Participant-level paired R2 instability

- **Status:** CONFIRMED - exclude from inference
- **Original/historical value:** Phase 3 paired_uv1_vs_uv2.csv includes reg R2 mean_diff_uv1_minus_uv2 -49.370118, CI [-119.666779,-1.819099], wilcoxon NaN. Phase 4.1 flags NOT SUPPORTED.
- **Historical source:** results/phase3_full_run1/tables/paired_uv1_vs_uv2.csv; results/phase4_1_resolution/final_phase4_1_report.md
- **Independent recalculated value:** Recalculated participant-level paired R2: n_participants=47 valid (102 undefined due SS_tot==0 with n_eyes<=2), mean_diff -49.370118, CI [-123.049,-2.644] (bootstrap seed 42, 5000 resamples), Wilcoxon p=0.072663 over 47 nonzero pairs. Metric is unstable/undefined for many participants.
- **Recalculated source:** uv1_uv2_statistical_comparison.csv
- **Explanation:** Per-participant R2 is mathematically ill-conditioned when participant has identical y_true or very small SS_tot (common with 1-2 eyes).
- **Impact on paper:** Exclude participant-level paired R2 from inferential claims; use MAE/RMSE/within-threshold for paired regression comparison.

## D13-06 — Baseline_majority prevalence/PR-AUC interpretation

- **Status:** CONFIRMED - interpretation caveat required
- **Original/historical value:** Baseline_majority cls metrics: Accuracy 0.6530, Sensitivity 1.0, Specificity 0.0, ROC_AUC 0.5, PR_AUC 0.6530, Brier 0.3470.
- **Historical source:** results/phase3_full_run1/tables/model_comparison_cls.csv; results/phase4_1_resolution/baseline_interpretation.md
- **Independent recalculated value:** Recalculated from frozen OOF: 291 rows, y_true myopia=190 normal=101, prevalence=0.652921; constant positive prediction gives TN=0,FP=101,FN=0,TP=190, Sens=1.0, Spec=0.0, ROC_AUC=0.5, PR_AUC=0.652921 (=prevalence), Brier=0.347079.
- **Recalculated source:** recalculated_classification_metrics.csv
- **Explanation:** Metrics are mathematically correct for a prevalence/constant-positive baseline; PR-AUC equals prevalence and must not be interpreted as discrimination.
- **Impact on paper:** Always report Baseline_majority with prevalence/confusion-matrix context; do not compare PR-AUC without caveat.

## D13-07 — Historical -0.25 D vs frozen -0.50 D cutoff

- **Status:** CONFIRMED - cutoff separation required
- **Original/historical value:** Historical PRIMARY/v3-era analyses used -0.25 D in some evaluation contexts; Phase 2 froze -0.50 D. 21 eye records (12 participants) change label between -0.25 and -0.50.
- **Historical source:** results/phase2/protocol_freeze.md; results/tables/primary_hybrid_cutoff_differences.csv; results/model_audit/uv1_vs_uv2_deep_audit.md; results/tables/primary_metrics_cv_holdout.csv
- **Independent recalculated value:** Phase 13 recalculation uses only frozen Phase 3 OOF predictions with y_true_cls at -0.50 D. No -0.25 D metrics recalculated.
- **Recalculated source:** recalculated_regression_metrics.csv; recalculated_classification_metrics.csv
- **Explanation:** Mixing -0.25 and -0.50 era metrics invalidates comparison. Historical -0.25 results may be retained only as explicitly labeled historical sensitivity/context.
- **Impact on paper:** Final paper must use -0.50 D frozen results for primary claims; any -0.25 D historical value must be labeled historical/non-primary.

## D13-08 — Historical overlapping holdout in primary_metrics_cv_holdout.csv

- **Status:** CONFIRMED - exclude as validation evidence
- **Original/historical value:** results/tables/primary_metrics_cv_holdout.csv contains cv and holdout rows (e.g., HybridUV2 holdout Acc 1.0, AUC 1.0).
- **Historical source:** results/tables/primary_metrics_cv_holdout.csv; results/phase2/protocol_freeze.md; results/phase4_1_resolution/final_phase4_1_report.md
- **Independent recalculated value:** Not recalculated; Phase 2/4/5 state old overlapping holdout is not independent external validation. Phase 13 uses only Phase 3 nested CV OOF.
- **Recalculated source:** PHASE13_STATISTICAL_AUDIT_REPORT.md (no recalculation of holdout)
- **Explanation:** Overlapping holdout can inflate performance and is not independent evidence.
- **Impact on paper:** Do not present historical overlapping holdout as external/clinical validation; if mentioned, label as historical non-independent holdout.

## D13-09 — Duplicate same-participant left/right identical rows

- **Status:** CONFIRMED - limitation disclosure
- **Original/historical value:** Phase 4/4.1: 90 duplicate rows in 45 groups/45 participants; all same-participant left/right pairs, identical 11 baseline features+sphere+outer_fold; not deleted.
- **Historical source:** results/phase4_audit/reports/data_leakage_audit.md; results/phase4_1_resolution/duplicate_measurement_investigation.xlsx; results/phase4_1_resolution/final_phase4_1_report.md
- **Independent recalculated value:** Not modified/recalculated beyond existing frozen OOF; counts and pids preserved from Phase 4.1.
- **Recalculated source:** statistical_discrepancy_register.md; historical sources
- **Explanation:** Not cross-participant leakage, but can influence fold variance/weighting; sensitivity analysis was recommended historically.
- **Impact on paper:** Disclose in limitations; do not silently drop or alter records.

## D13-10 — Phase 5 deployment report vs frozen OOF metrics

- **Status:** DISCREPANCY - requires paper correction
- **Original/historical value:** Phase 5 model_selection_report.md gives UV2 reg and RF/UV2 cls numbers not matching Phase 3/4 recalculated fold-mean table values (see D13-02/D13-03).
- **Historical source:** results/phase5_deployment/model_selection_report.md
- **Independent recalculated value:** Frozen OOF recalculation confirms Phase 3 model_comparison_*.csv and Phase 4 recalculated summaries. Phase 5 values should not be used as Phase 3 CV performance without reconciliation.
- **Recalculated source:** recalculated_regression_metrics.csv; recalculated_classification_metrics.csv
- **Explanation:** Deployment selection document may have used a different aggregation/extraction; provenance unclear from the report text alone.
- **Impact on paper:** Final paper should cite Phase 3/Phase 13 verified OOF metrics for CV performance; treat Phase 5 selection report as deployment decision artifact requiring correction/caveat.

## D13-11 — Per-participant ROC_AUC/PR_AUC not testable by participant-level Wilcoxon

- **Status:** CONFIRMED - method limitation
- **Original/historical value:** Phase 3 paired comparison included cls Brier/Accuracy only; ROC_AUC/PR_AUC not in Phase 3 paired table.
- **Historical source:** results/phase3_full_run1/tables/paired_uv1_vs_uv2.csv
- **Independent recalculated value:** Participant-level ROC_AUC/PR_AUC are undefined (n_eyes<=2 per participant); Wilcoxon not applicable. Pooled OOF ROC_AUC/PR_AUC can be compared descriptively but not by this paired participant test.
- **Recalculated source:** uv1_uv2_statistical_comparison.csv
- **Explanation:** AUC requires ranking/positive-negative pairs; per-participant with 1-2 eyes is degenerate.
- **Impact on paper:** Do not claim participant-level paired Wilcoxon for ROC_AUC/PR_AUC; report pooled OOF values separately.
