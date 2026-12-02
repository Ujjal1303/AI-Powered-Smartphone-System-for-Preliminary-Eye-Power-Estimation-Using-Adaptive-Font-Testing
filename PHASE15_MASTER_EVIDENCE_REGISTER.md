# PHASE15 Master Evidence Register

- Generated (UTC): 2026-11-28T17:23:15Z
- Scope: Read-only consolidation of Phases 1-14 evidence. No retraining, no dataset/model/figure modification, no prior deliverable overwrite.
- Integrity baseline: `C:\Users\User\AppData\Local\Temp\opencode\phase15_baseline.json` (2238 files, SHA-256, excludes .venv/browser_artifacts/.git/__pycache__).

## 1. Authoritative Evidence Sources

| Phase | Key deliverable(s) | Role | Verification |
|---|---|---|---|
| Phase 2 | `results/phase2/protocol_freeze.md`; `results/phase2/evaluation_protocol.md` | Frozen -0.50D cutoff, cohort, nested CV protocol | VERIFIED (protocol, pre-execution) |
| Phase 3 | `results/phase3_full_run1/reports/final_training_report.md`; `validation_and_leakage_report.md`; `predictions/outer_test_predictions_all.csv` | Authoritative frozen OOF CV predictions/metrics/leakage checks | VERIFIED; Phase 12/13 reproduced/recalculated |
| Phase 4/4.1 | `results/phase4_audit/audit_summary.md`; `results/phase4_1_resolution/final_phase4_1_report.md` | Independent audit/reconciliation; minor discrepancies documented | VERIFIED WITH QUALIFICATIONS (D13-xx) |
| Phase 5 | `results/phase5_deployment/model_selection_report.md`; `deployment_readiness_report.md` | Deployment selection/readiness; prose metric conflicts with Phase 13 | VERIFIED_WITH_QUALIFICATION / CONFLICTS NOTED |
| Phase 10 | `PHASE10_EXECUTION_EVIDENCE_REPORT.md`; `missing_evidence_register.md`; `deployment_test_summary.md` | Clinical/deployment evidence recovery; Tier-1 clinical evidence NOT FOUND | VERIFIED (forensic) |
| Phase 11 | `participant_31_209_reconciliation_report.md`; `participant_31_209_evidence_matrix.csv` | Participant 31/209 reconciliation | VERIFIED_WITH_QUALIFICATION (per-eye unresolved) |
| Phase 12 | `PHASE12_MODEL_REPRODUCIBILITY_REPORT.md` | Frozen model/prediction reproducibility | VERIFIED |
| Phase 13 | `PHASE13_STATISTICAL_AUDIT_REPORT.md`; `recalculated_regression_metrics.csv`; `recalculated_classification_metrics.csv`; `uv1_uv2_statistical_comparison.csv`; `statistical_discrepancy_register.md` | Authoritative statistical recalculation and discrepancy register | VERIFIED (authoritative numeric source) |
| Phase 14 | `PHASE14_FIGURE_PROVENANCE_AUDIT.md`; `complete_figure_inventory.csv`; `figure_source_traceability.csv`; `figure_correction_register.csv`; `final_fydp_figure_sequence.md` | Figure/table provenance and suitability | VERIFIED (audit) |

## 2. Final Authoritative Numerical Reference (selected)

| metric_id | category | metric | value | unit | aggregation | n_participants | n_eyes | verification_status |
|---|---|---|---|---|---|---|---|---|
| M001 | dataset_counts | Raw measurement files | 958 | files | inventory |  |  | VERIFIED |
| M003 | dataset_counts | PRIMARY modelling cohort participants | 149 | participants | frozen |  | 291 | VERIFIED |
| M004 | dataset_counts | PRIMARY modelling cohort eyes | 291 | eyes | frozen | 149 |  | VERIFIED |
| M005 | dataset_counts | Myopia eyes @ -0.50D | 190 | eyes | frozen | 149 | 291 | VERIFIED |
| M007 | model_evaluation_sample | Outer-test predictions | 4074 | rows | outer_test_oof | 149 | 291 | VERIFIED |
| M008 | cv_design | Outer CV folds | 5 | folds | outer | 149 | 291 | VERIFIED |
| M010 | regression_uv1 | UV1 MAE | 0.662996 ± 0.056195 | D | fold_mean±sd | 149 | 291 | VERIFIED |
| M015 | regression_uv1 | UV1 R2 | 0.767424 |  | pooled_oof | 149 | 291 | VERIFIED_WITH_QUALIFICATION |
| M016 | regression_uv1 | UV1 within ±0.50D | 0.560214 ± 0.065093 | proportion | fold_mean±sd | 149 | 291 | VERIFIED |
| M021 | regression_uv2 | UV2 R2 | 0.758259 ± 0.092651 |  | fold_mean±sd | 149 | 291 | VERIFIED_WITH_QUALIFICATION |
| M022 | regression_uv2 | UV2 R2 | 0.780042 |  | pooled_oof | 149 | 291 | VERIFIED_WITH_QUALIFICATION |
| M027 | classification_uv1 | UV1 PR-AUC | 0.988522 ± 0.005505 |  | fold_mean±sd | 149 | 291 | VERIFIED |
| M028 | classification_uv1 | UV1 Brier | 0.065295 ± 0.015452 |  | fold_mean±sd | 149 | 291 | VERIFIED |
| M029 | classification_uv2 | UV2 Accuracy | 0.917467 ± 0.033221 | proportion | fold_mean±sd | 149 | 291 | VERIFIED |
| M033 | classification_uv2 | UV2 Brier | 0.058168 ± 0.014806 |  | fold_mean±sd | 149 | 291 | VERIFIED |
| M034 | classification_rf | Random Forest Accuracy | 0.917705 ± 0.032804 | proportion | fold_mean±sd | 149 | 291 | VERIFIED |
| M039 | statistical_comparison | UV1 vs UV2 MAE Wilcoxon p | 0.126414 | p-value | participant_paired | 149 | 291 | VERIFIED |
| M040 | statistical_comparison | UV1 vs UV2 Accuracy Wilcoxon p | 0.975892 | p-value | participant_paired | 149 | 291 | VERIFIED |
| M041 | statistical_comparison | UV1 vs UV2 RMSE Wilcoxon p | 0.010430 | p-value | participant_paired | 149 | 291 | VERIFIED_WITH_QUALIFICATION |
| M042 | statistical_comparison | UV1 vs UV2 Brier Wilcoxon p | 0.000034 | p-value | participant_paired | 149 | 291 | VERIFIED_WITH_QUALIFICATION |
| M043 | reproducibility | CV predictions reproduced | 4074 | predictions | frozen_oof | 149 | 291 | VERIFIED |
| M044 | reproducibility | Fold-model groups passed | 70/70 | groups | frozen_oof | 149 | 291 | VERIFIED |
| M045 | reproducibility | Deployment inference tests reproduced | 23/23 | tests | deployment_inference | 149 | 291 | VERIFIED |
| M046 | software_testing | Software tests passed | 157/158 | tests | archived |  |  | VERIFIED_WITH_QUALIFICATION |
| M047 | software_testing | Waitress stability | 37/37 | checks | controlled_local |  |  | VERIFIED_WITH_QUALIFICATION |
| M048 | clinical_validation | Genuine clinical deployment sessions | 0 | sessions | prospective |  |  | VERIFIED |
| M049 | tier2_replay_nonclinical | Tier-2 replay records (non-clinical) | 40 | rows | replayed_dataset | 10 | 20 | VERIFIED_WITH_QUALIFICATION |

Full table: `authoritative_research_metrics.csv` (49 rows).

## 3. Scientific Claim Register Summary

- Total claims inventoried: **30**
- VERIFIED: **20**
- VERIFIED_WITH_QUALIFICATION: **10**

Full register: `master_scientific_claim_register.csv`.

## 4. Reconciled Conflicts

| Conflict | Resolution | Evidence |
|---|---|---|
| Phase 4/5 prose CV metrics differ from frozen OOF recalculation | Use Phase 13/recalculated metrics as authoritative; treat Phase 5 prose values as discrepant (D13-02/03/10). | `PHASE13_STATISTICAL_AUDIT_REPORT.md`; `statistical_discrepancy_register.md` |
| -0.25D vs -0.50D cutoff | Primary claims use frozen -0.50D; -0.25D historical only (21 eyes change). | `results/phase2/protocol_freeze.md`; D13-07 |
| Fold mean vs pooled OOF | Report separately; never combine. | D13-01; Phase 13 report |
| UV1 vs UV2 significance | MAE p=0.126, Acc p=0.976 not significant; RMSE/Brier supporting with caution; R2 paired inference excluded. | `uv1_uv2_statistical_comparison.csv` |
| Tier-2 replay vs clinical validation | Tier-2 is non-clinical replay; clinical validation NOT FOUND. | Phase 10 reports |
| PRIMARY v3 reproducibility | Not reproducible without retraining; historical only. | Phase 12 R3 |

## 5. Figure/Table Evidence

- Phase 14: 139 unique figure entities, 206 files, 47 XLSX tables. 28 caption-correction, 38 regeneration, 71 unsuitable, 2 unverified source, 0 approved without correction.
- Final-paper figures should follow `final_fydp_figure_sequence.md` and Phase 14 correction register; core CV evidence = Phase 3 frozen OOF figures 01-18 after caption correction.

## 6. Unresolved Risk Summary

- Total risks: **14**
- CRITICAL: **1**
- HIGH: **7**
- MEDIUM: **6**

| risk_id | priority | area | status | issue |
|---|---|---|---|---|
| R01 | CRITICAL | Clinical validation | OPEN | No genuine prospective clinical deployment sessions found (Tier-1=0). |
| R02 | HIGH | Historical metric conflict | OPEN | Phase 4/5 prose contains UV2/RF metrics inconsistent with Phase 13 frozen OOF recalculation (D13-02/03/10). |
| R03 | HIGH | PRIMARY v3 reproducibility | OPEN | PRIMARY v3 per-participant predictions not reproducible from archived artifacts without retraining. |
| R04 | HIGH | Participant identity / bilateral support | OPEN | Participants 31 and 209 have identical left/right raw measurement files; 209 missing from label.xlsx and has cohort-role inconsistency. |
| R05 | MEDIUM | Duplicate measurements | OPEN | 45 same-participant L/R identical pairs (90 rows) retained in frozen cohort. |
| R06 | HIGH | Cutoff/label history | OPEN | -0.25D historical results conflict with frozen -0.50D; 21 eye records change class. |
| R07 | HIGH | Unexecuted PV tests / human acceptance | OPEN | PV-01..PV-12 not executed; no human/manual acceptance. |
| R08 | MEDIUM | Flask stability | OPEN | Intermittent Flask dev server WinError 10054 during consecutive-load probe (1/158). |
| R09 | HIGH | Security posture | OPEN | No authentication/TLS; localhost-only research/demo constraints. |
| R10 | MEDIUM | Unverified figure provenance | OPEN | 2 SHAP figure entities have unverified sources; 71 legacy figures unsuitable; 38 need regeneration. |
| R11 | MEDIUM | Statistical inference limitations | OPEN | Participant-level paired R2 unstable; per-participant ROC-AUC/PR-AUC not testable; multiple comparisons for RMSE/Brier. |
| R12 | MEDIUM | Raw data utilization / provenance gaps | OPEN | 958 raw files/430 parsed IDs reconcile down to 149/291 cohort; Phase 6/9/10 formal records missing; no .git history. |
| R13 | MEDIUM | Reported false-positive case | OPEN | Reported -1.69 D / 97.5% case not found as exact evidence. |
| R14 | HIGH | Tier-2 replay misinterpretation | OPEN | Tier-2 replay metrics exist but are non-clinical dataset replay. |

## 7. Final-Paper Readiness Boundary

- **Can claim:** frozen internal nested CV performance (with aggregation/cutoff/method qualifications), reproducibility of frozen OOF/deployment inference tests, documented deployment software testing in controlled local context, and audited limitations.
- **Cannot claim:** clinical validation, prospective clinical deployment performance, production readiness, secure deployment, participant-level R2 superiority, or unqualified UV2 superiority.

## 8. Deliverables

- `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\PHASE15_MASTER_EVIDENCE_REGISTER.md`
- `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\master_scientific_claim_register.csv`
- `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\authoritative_research_metrics.csv`
- `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\final_paper_evidence_map.md`
- `E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\unresolved_research_risk_register.csv`

## 9. Integrity Verification

- Post-run verification (SHA-256, same excludes): baseline=2238, current=2243, added=5, removed=0, modified=0. Added exactly the 5 expected Phase 15 deliverables.