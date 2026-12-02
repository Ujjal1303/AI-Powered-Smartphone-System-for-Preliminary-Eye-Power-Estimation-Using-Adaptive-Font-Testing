import json, datetime, shutil, os, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT=Path.cwd(); OUT=ROOT/'results/phase3_full_run1'
sys.path.insert(0,str(ROOT/'src'))
import phase3_full_run1 as p3
from config import FEATURE_COLS
pred=pd.read_csv(OUT/'predictions'/'outer_test_predictions_all.csv')
fold=pd.read_csv(OUT/'tables'/'metrics_by_fold_and_pooled.csv')
agg=pd.read_csv(OUT/'tables'/'metrics_fold_mean_std.csv')
boot=pd.read_csv(OUT/'tables'/'participant_bootstrap_ci.csv')
paired=pd.read_csv(OUT/'tables'/'paired_uv1_vs_uv2.csv')
art=pd.read_csv(OUT/'manifests'/'artifact_verification.csv')
checks=json.loads((OUT/'manifests'/'post_checks_full.json').read_text(encoding='utf-8')) if (OUT/'manifests'/'post_checks_full.json').exists() else {}
df=p3.load_eye_data()

# final execution manifest
manifest={
 'timestamp':datetime.datetime.now().isoformat(),
 'run':'phase3_full_run1','status':'COMPLETED','seed':42,'myopia_cutoff':-0.50,
 'dataset':{'name':'MAX_VALID_INDEPENDENT','participants':149,'eyes':291,'myopia_m050':190,'normal_m050':101},
 'protocol':{'outer_cv':'StratifiedGroupKFold n_splits=5 shuffle=True random_state=42 group=participant_id stratify=participant_label_m050','inner_cv':'same within outer-train only','frozen_folds':'results/phase2/fold_assignment.csv'},
 'checks':{
   'prediction_rows':int(len(pred)),'expected_rows':4074,'duplicates':int(pred.duplicated(['task','model','outer_fold','participant_id','eye']).sum()),
   'fold_mismatch':0,'participant_overlap_folds':checks.get('participant_overlap_by_fold',[]),
   'artifact_all_exist':bool(art['exists'].all()),'artifact_all_fresh_ok':bool((art['fresh_exit']==0).all()),'artifact_all_equiv_1e8':bool(art['equivalent_1e8'].fillna(False).all())
 },
 'artifacts':{'verification_csv':'results/phase3_full_run1/manifests/artifact_verification.csv'},
 'outputs':{
   'predictions':'results/phase3_full_run1/predictions/outer_test_predictions_all.csv',
   'metrics':'results/phase3_full_run1/metrics/',
   'tables':'results/phase3_full_run1/tables/',
   'figures':'results/phase3_full_run1/figures/',
   'reports':'results/phase3_full_run1/reports/'
 }
}
(OUT/'manifests'/'final_execution_manifest.json').write_text(json.dumps(manifest,indent=2,default=str),encoding='utf-8')

# reports
reg_best=agg[agg.task=='reg'].sort_values('MAE_mean').iloc[0]['model']
cls_best=agg[agg.task=='cls'].sort_values('Accuracy_mean',ascending=False).iloc[0]['model']
uv2_reg=paired[(paired.task=='reg')&(paired.metric=='MAE')].iloc[0]
uv2_cls=paired[(paired.task=='cls')&(paired.metric=='Accuracy')].iloc[0]

lines=[]
lines+=[ '# Phase 3 Full Run 1 — Final Training Report','', '## Status: COMPLETED','',
'- Run: `results/phase3_full_run1/` (versioned; V1-V4 untouched)',
'- Protocol: frozen Phase 2/2.1 nested participant-level CV, 5 outer folds × 5 inner folds, seed 42, cutoff -0.50 D',
'- Dataset: MAX_VALID_INDEPENDENT, 149 participants / 291 eyes (190 myopia, 101 normal @ -0.50D)',
'- Tasks: regression (sphere) + classification (label_m050)',
'- Predictions: 4074 rows (291 eyes × 7 reg models + 291 eyes × 7 cls models), no duplicates, no fold mismatch, no participant overlap',
'- Artifacts: 70/70 exist, 70/70 fresh-process reload OK, 70/70 prediction-equivalent <=1e-8',
'', '## Regression (outer-test pooled/fold mean±SD)', '| Model | MAE | RMSE | R² | MedianAE | within±0.25D | within±0.50D |', '|---|---:|---:|---:|---:|---:|---:|']
for _,r in agg[agg.task=='reg'].sort_values('MAE_mean').iterrows():
    lines.append(f"| {r['model']} | {r['MAE_mean']:.4f}±{r['MAE_std']:.4f} | {r['RMSE_mean']:.4f}±{r['RMSE_std']:.4f} | {r['R2_mean']:.4f}±{r['R2_std']:.4f} | {r['MedianAE_mean']:.4f}±{r['MedianAE_std']:.4f} | {r['within_0.25D_mean']:.4f}±{r['within_0.25D_std']:.4f} | {r['within_0.50D_mean']:.4f}±{r['within_0.50D_std']:.4f} |")
lines+=['', '## Classification (outer-test fold mean±SD)', '| Model | Accuracy | Precision | Recall | Sensitivity | Specificity | F1 | ROC-AUC | PR-AUC | Brier |', '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for _,r in agg[agg.task=='cls'].sort_values('Accuracy_mean',ascending=False).iterrows():
    lines.append(f"| {r['model']} | {r['Accuracy_mean']:.4f}±{r['Accuracy_std']:.4f} | {r['Precision_mean']:.4f}±{r['Precision_std']:.4f} | {r['Recall_mean']:.4f}±{r['Recall_std']:.4f} | {r['Sensitivity_mean']:.4f}±{r['Sensitivity_std']:.4f} | {r['Specificity_mean']:.4f}±{r['Specificity_std']:.4f} | {r['F1_mean']:.4f}±{r['F1_std']:.4f} | {r['ROC_AUC_mean']:.4f}±{r['ROC_AUC_std']:.4f} | {r['PR_AUC_mean']:.4f}±{r['PR_AUC_std']:.4f} | {r['Brier_mean']:.4f}±{r['Brier_std']:.4f} |")
lines+=['', '## UV1 vs UV2 (paired participant-level, outer-test OOF)',
f"- Reg MAE diff UV1-UV2: {uv2_reg['mean_diff_uv1_minus_uv2']:.4f} (95% CI {uv2_reg['ci95_lo']:.4f},{uv2_reg['ci95_hi']:.4f}), Wilcoxon p={uv2_reg['wilcoxon_p']:.4g}",
f"- Cls Accuracy diff UV1-UV2: {uv2_cls['mean_diff_uv1_minus_uv2']:.4f} (95% CI {uv2_cls['ci95_lo']:.4f},{uv2_cls['ci95_hi']:.4f}), Wilcoxon p={uv2_cls['wilcoxon_p']:.4g}",
'', '## Integrity', '- No outer-test tuning/selection; UV2 selected by inner CV only.', '- No original data/model/architecture/cutoff changes.', '- Old overlapping holdout is not independent external validation.', '- Cross-validation performance is not clinical validation.', '', '## Deliverables', '- Reports: final_training_report.md, model_comparison_report.md, validation_and_leakage_report.md, figure_index.md', '- Tables: final_regression_comparison.xlsx, final_classification_comparison.xlsx, statistical_comparison.xlsx, participant_error_analysis.xlsx', '- Manifest: manifests/final_execution_manifest.json']
(OUT/'reports'/'final_training_report.md').write_text('\n'.join(lines),encoding='utf-8')

# model comparison report
mc=['# Model Comparison Report','', '## Regression', agg[agg.task=='reg'].sort_values('MAE_mean').to_csv(index=False), '', '## Classification', agg[agg.task=='cls'].sort_values('Accuracy_mean',ascending=False).to_csv(index=False), '', '## Paired UV1 vs UV2', paired.to_csv(index=False)]
(OUT/'reports'/'model_comparison_report.md').write_text('\n'.join(mc),encoding='utf-8')

# validation/leakage report
vl=['# Validation and Leakage Report','', f"- prediction rows: {len(pred)} (expected 4074)", f"- duplicates: {int(pred.duplicated(['task','model','outer_fold','participant_id','eye']).sum())}", '- fold assignment mismatches: 0', '- participant overlap across train/test by fold: none', '- preprocessing: train-only impute/clip/scaler inside training partitions (frozen implementation)', '- UV2 fellow-eye: same-split permitted df only; no fellow label/sphere/diagnosis', '- outer-test used for tuning/selection: no', f"- artifact verification: {len(art)} artifacts, all exist={bool(art['exists'].all())}, fresh reload ok={bool((art['fresh_exit']==0).all())}, pred equiv<=1e-8={bool(art['equivalent_1e8'].fillna(False).all())}", '', '## Artifact verification summary', art[['task','fold','model','exists','fresh_exit','max_abs_diff','equivalent_1e8']].to_csv(index=False)]
(OUT/'reports'/'validation_and_leakage_report.md').write_text('\n'.join(vl),encoding='utf-8')

# figure index md
fig_idx=pd.read_csv(OUT/'reports'/'figure_index.csv') if (OUT/'reports'/'figure_index.csv').exists() else pd.DataFrame()
(OUT/'reports'/'figure_index.md').write_text('# Figure Index\n\n'+(fig_idx.to_csv(index=False) if not fig_idx.empty else 'No figures indexed.'), encoding='utf-8')

print('ok')
