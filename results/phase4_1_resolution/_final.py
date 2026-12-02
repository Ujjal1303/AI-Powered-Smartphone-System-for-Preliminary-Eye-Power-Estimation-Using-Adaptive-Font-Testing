from pathlib import Path
import json, datetime
ROOT=Path.cwd(); OUT=ROOT/'results/phase4_1_resolution'
now=datetime.datetime.now().isoformat(timespec='seconds')
txt=f"""# Phase 4.1 — Minor Audit Issue Resolution Report

Generated: {now}
Scope: resolve Phase 4 minor issues only. No retraining, no tuning, no dataset/model modification, no duplicate deletion, no Phase 3/4 overwrites.

## 1) Duplicate measurement investigation — RESOLVED (documented)
- 90 rows / 45 groups / 45 participants, all within same participant, all left/right pairs, identical on all 11 baseline features + sphere + outer fold.
- Affected participant IDs: 36,50,220,222,233,234,236,237,239,240,244,245,251,253,260,261,268,271,272,273,275,281,282,283,284,285,286,290,294,306,310,317,318,319,320,352,354,363,393,397,398,399,400,401,402.
- Evidence suggests mirrored/duplicated left-right records or data-collection artifact (identical behavioral features and same sphere in both eyes). Not cross-participant leakage.
- **No records deleted/modified.** Recommendation: verify against raw acquisition logs/device exports; run sensitivity analysis excluding these 45 participants or one eye per pair in a separate future analysis; if confirmed artifact, document exclusion criteria prospectively.
- Artifact: `duplicate_measurement_investigation.xlsx`.

## 2) UV1 vs UV2 classification statistical consistency — RESOLVED
- Original Phase 3 p=1.0 preserved. Recalculated documented value: Wilcoxon signed-rank, zero_method='wilcox', two-sided, n=149, 15 nonzero differences, p=0.975892, diff 0.0000, 95% CI [-0.030285,0.033557].
- Discrepancy due to zero-difference/tie handling; all methods non-significant. 
- Artifacts: `statistical_consistency_report.md`, `corrected_statistical_comparison.xlsx`.

## 3) Participant-level R² paired statistics — FLAGGED UNSUPPORTED
- Phase 3 paired R² row had NaN/extreme unstable values; mathematically inappropriate for small per-participant samples/constant targets. Excluded from corrected statistical comparison; use MAE/RMSE/MedianAE/within-thresholds.

## 4) Baseline classifier interpretation — RESOLVED
- Baseline_majority predicts constant Myopia: Sensitivity=1.0, Specificity=0.0, ROC-AUC=0.5, PR-AUC=0.6529 (=prevalence), n=291, prevalence 190/291.
- PR-AUC is prevalence-driven, not discriminative. Reporting note added. Artifact: `baseline_interpretation.md`.

## 5) Fold-mean vs pooled OOF — RESOLVED
- Primary model comparison: fold mean ± SD over 5 outer folds. Pooled OOF reported separately. R² can differ materially. Artifact: `fold_vs_pooled_reconciliation.md`.

## 6) Figure captions — RESOLVED
- Caption corrections add n, OOF/descriptive source, units, cutoff, CI/p annotations, and baseline-prevalence caveat. Artifact: `figure_caption_corrections.md`.

## Outputs
- duplicate_measurement_investigation.xlsx
- statistical_consistency_report.md
- corrected_statistical_comparison.xlsx
- baseline_interpretation.md
- figure_caption_corrections.md
- fold_vs_pooled_reconciliation.md
- final_phase4_1_report.md

## Status
All Phase 4 minor issues addressed with documented evidence/corrections. No original Phase 3/4 outputs modified.
"""
(OUT/'final_phase4_1_report.md').write_text(txt,encoding='utf-8')
print('ok')
