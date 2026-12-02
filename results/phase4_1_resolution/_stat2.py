from pathlib import Path
import pandas as pd, numpy as np, json
ROOT=Path.cwd(); OUT=ROOT/'results/phase4_1_resolution'; P4=ROOT/'results/phase4_audit'
# statistical consistency report
stat=pd.read_excel(OUT/'corrected_statistical_comparison.xlsx')
reg=stat[stat.task=='reg'].iloc[0]; cls=stat[stat.task=='cls'].iloc[0]
r=f"""# Statistical Consistency Report

## UV1 vs UV2 paired participant-level comparison (OOF, n=149 participants)

| Task | Metric | Mean diff UV1-UV2 | 95% CI | Phase 3 reported p | Recalc (zero_method=wilcox) | Pratt | Zeros-dropped | Nonzero diffs |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| reg | MAE | {reg['mean_diff_uv1_minus_uv2']:.6f} | [{reg['ci95_lo']:.6f},{reg['ci95_hi']:.6f}] | {reg['phase3_reported_p']:.3f} | {reg['scipy_wilcox_zero_wilcox_p']:.6f} | {reg['scipy_wilcox_pratt_p']:.6f} | {reg['zeros_dropped_p']:.6f} | {int(reg['n_nonzero_diff'])} |
| cls | Accuracy | {cls['mean_diff_uv1_minus_uv2']:.6f} | [{cls['ci95_lo']:.6f},{cls['ci95_hi']:.6f}] | {cls['phase3_reported_p']:.3f} | {cls['scipy_wilcox_zero_wilcox_p']:.6f} | {cls['scipy_wilcox_pratt_p']:.6f} | {cls['zeros_dropped_p']:.6f} | {int(cls['n_nonzero_diff'])} |

## Harmonization decision
- **Preserve original Phase 3 p-values**: reg p=0.331, cls p=1.0.
- **Documented consistent updated value**: use SciPy Wilcoxon signed-rank, `zero_method='wilcox'`, `correction=False`, two-sided (same method family as Phase 3). Recalculated: reg p=0.126414, cls p=0.975892.
- **Classification discrepancy explanation**: 134/149 participant accuracy differences are exactly zero; only 15 nonzero. Phase 3 reported p=1.0 (likely rounded/conservative reporting or different zero/tie handling), while standard SciPy zero_method='wilcox' yields p=0.975892. Pratt gives 0.809; zeros-dropped gives 1.0. All methods agree: **not statistically significant**.
- **Reporting rule**: report p=0.976 (Wilcoxon signed-rank, zero_method='wilcox', two-sided, n=149, 15 nonzero differences), with CI [-0.0303,0.0336]. Do not claim significance.

## Participant-level R² paired statistics
- Phase 3 included participant-level R² paired rows with NaN/extreme CIs (e.g. mean diff -49.37, CI [-119.67,-1.82], NaNs). This is **mathematically inappropriate/unstable**: R² at per-participant level is undefined or extreme when participant has few eyes or near-constant true values.
- **Action**: flag as NOT SUPPORTED for inference; exclude from corrected statistical comparison. Use MAE/RMSE/MedianAE/within-thresholds for participant-level paired regression comparisons.
"""
(OUT/'statistical_consistency_report.md').write_text(r,encoding='utf-8')

# fold-mean vs pooled reconciliation
reg=pd.read_csv(P4/'recalculated_metrics'/'regression_summary.csv')
cls=pd.read_csv(P4/'recalculated_metrics'/'classification_summary.csv')
lines=["# Fold-mean vs Pooled OOF Reconciliation","","## Rule","- **Model comparison primary metric**: fold mean ± SD across 5 outer folds (respects fold structure).","- **Pooled OOF**: computed over all 291 outer-test eyes pooled; reported separately as supplementary. May differ from fold mean, especially R².","","## Regression (MAE, R²)"]
lines.append("| Model | MAE fold mean±SD | MAE pooled OOF | R² fold mean±SD | R² pooled OOF |")
lines.append("|---|---:|---:|---:|---:|")
for _,x in reg.sort_values('MAE_fold_mean').iterrows():
    lines.append(f"| {x['model']} | {x['MAE_fold_mean']:.4f}±{x['MAE_fold_std']:.4f} | {x['MAE_pooled_oof']:.4f} | {x['R2_fold_mean']:.4f}±{x['R2_fold_std']:.4f} | {x['R2_pooled_oof']:.4f} |")
lines+=["","## Classification (F1, ROC-AUC, Brier)"]
lines.append("| Model | F1 fold mean±SD | F1 pooled OOF | ROC-AUC fold mean±SD | ROC-AUC pooled OOF | Brier fold mean±SD | Brier pooled OOF |")
lines.append("|---|---:|---:|---:|---:|---:|---:|")
for _,x in cls.sort_values('F1_fold_mean',ascending=False).iterrows():
    lines.append(f"| {x['model']} | {x['F1_fold_mean']:.4f}±{x['F1_fold_std']:.4f} | {x['F1_pooled_oof']:.4f} | {x['ROC_AUC_fold_mean']:.4f}±{x['ROC_AUC_fold_std']:.4f} | {x['ROC_AUC_pooled_oof']:.4f} | {x['Brier_fold_mean']:.4f}±{x['Brier_fold_std']:.4f} | {x['Brier_pooled_oof']:.4f} |")
(OUT/'fold_vs_pooled_reconciliation.md').write_text('\n'.join(lines),encoding='utf-8')
print('ok')
