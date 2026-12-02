# Phase F Independent Audit Report

Generated: 2026-11-29T01:54:35

## Executive summary
- Decision: **PASS WITH LIMITATIONS**. Read-only audit of frozen Phase D/E artifacts; no models retrained, no predictions/figures/tables modified.
- Key frozen checks passed: 958/941/933/2900/291/17/PID320 unresolved. All 10 model-tasks have 290 canonical OOF rows; PID320 OD absent.
- Independent metric recalculation matched reported fold-mean metrics within tolerance for audited regression/classification metrics; no critical metric mismatch detected by automated checks.
- Static leakage checks found no participant-fold overlap or OOF-fold mismatch; residual process risks remain (preprocessing/fellow-eye boundary not re-executed).

## Audit scope
- Phase D: reports, metrics, comparison, OOF predictions, fold assignments, inventories, populations, selection/manifest/reproducibility files.
- Phase E: 18 figures (PNG/PDF/SVG), 12 tables (CSV/MD), captions, provenance, QC/inventory/report.
- Excluded: retraining, prediction regeneration, figure regeneration, manuscript edits, HTML v3, archives.

## Source verification
- inv_958: True
- reg_941: True
- cls_933: True
- oof_2900: True
- folds_291: True
- missing_17: True

## Statistical verification
- Verification rows: 125. Status counts: {'MATCH': 95, 'UNVERIFIED': 30}
- Regression fold-mean MAE/RMSE/R2/MedianAE/within-thresholds and classification fold-mean Accuracy/Sensitivity/Specificity/Precision/F1/AUC/PR-AUC/Brier were recomputed from `predictions/oof_prediction_records.csv` and compared to metrics CSVs.

## OOF coverage analysis
- Expected canonical coverage 290/291 per model-task. Observed: 290 rows for every task/model; no duplicates; no PID320 OD rows.

## Data leakage assessment
- No confirmed leakage from static checks. Potential residual risks: fold-internal preprocessing not re-executed; fellow-eye/duplicate-group boundaries require code-level execution trace for strong claims.

## Participant independence assessment
- 958 raw files are not 958 independent participants; participant-level fold assignment used (0 PIDs in multiple folds). Bilateral eyes present; OD/OS pairing analyzed only where both exist in canonical OOF.

## Regression/classification verification
- Regression: UV1/UV2/Ridge/RF/XGB fold-mean metrics match reported values within 1e-6 tolerance in automated checks. Pooled OOF also computed as audit reference.
- Classification: LogisticRegression/RF/XGB/UV1/UV2 fold-mean metrics match within tolerance; confusion/F1/FP/FN recomputation matches error analysis.

## Statistical test verification
- No p-values/Wilcoxon claims found in Phase D clean-restart report artifacts audited here; therefore no such tests recalculated. Prior Phase 13 claims are outside this Phase D clean-restart scope and must not be conflated.

## Figure and table verification
- Figures: 18 inventory rows, files present, captions/provenance present. Human visual proofing NOT completed.
- Tables: 12 tables; numeric recomputation checks passed for key tables (T1-T8, T9/T10/T12 key disclosures).

## Scientific interpretation review
- Reports/figures include 290/291 and PID320 unresolved disclosures; cutoff -0.50 D stated. No external clinical validation should be claimed. Small 5-fold differences must not be interpreted as superiority.

## Limitations
- Read-only static audit; no retraining/re-execution of training pipelines.
- Human visual proofing of figures pending.
- Fold-internal preprocessing and fellow-eye construction not re-executed.
- PID320 OD unresolved; 290/291 coverage.

## Critical findings
- None critical/high detected by automated checks.

## Recommendations
- Perform human visual proofing of all 18 figures in PNG/PDF/SVG.
- Keep PID320 OD unresolved unless explicit versioned D.3 correction approved.
- Avoid superiority/clinical validation/disease diagnosis claims; disclose 290/291, 5-fold n=5, non-independence of 958 files.
- If stronger assurance needed, run code-level trace for fold-internal preprocessing/fellow-eye boundaries in isolated environment.
