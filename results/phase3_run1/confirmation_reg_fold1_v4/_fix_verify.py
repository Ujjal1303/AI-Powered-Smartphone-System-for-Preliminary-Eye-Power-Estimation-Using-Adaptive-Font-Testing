import json, subprocess, sys, shutil, datetime
from pathlib import Path
import numpy as np, pandas as pd, joblib
ROOT=Path.cwd(); V4=ROOT/'results/phase3_run1/confirmation_reg_fold1_v4'
sys.path.insert(0,str(ROOT/'src')); import phase3_run1_train as p3
MODELS=['Baseline_mean','Linear_Regression','Random_Forest','XGBoost','MLP','UV1','UV2']
tol=1e-8
df=p3.load_eye_data(); df_te=df[df.outer_fold==1].copy().reset_index(drop=True)
keys=df_te[['participant_id','eye']].copy()
saved=pd.read_csv(V4/'predictions/outer_test_predictions_all.csv')
report=json.loads((V4/'final_v4_execution_manifest.json').read_text(encoding='utf-8'))
for m in MODELS:
    npy=V4/f'_fresh_{m}.npy'
    r=report['model_verification'][m]
    sm=saved[saved.model==m][['participant_id','eye','y_pred']].copy()
    if npy.exists():
        p=np.load(npy).astype(float)
        fresh=pd.DataFrame({'participant_id':keys['participant_id'].values,'eye':keys['eye'].values,'y_pred_fresh':p})
        mg=fresh.merge(sm.rename(columns={'y_pred':'y_pred_saved'}),on=['participant_id','eye'],how='inner')
        r['fresh_n']=int(len(fresh)); r['saved_n']=int(len(sm)); r['merged_n']=int(len(mg))
        if len(mg)==58:
            r['max_abs_diff']=float(np.max(np.abs(mg['y_pred_fresh'].values-mg['y_pred_saved'].values)))
            r['pred_equivalent']=bool(r['max_abs_diff']<=tol)
        else:
            r['max_abs_diff']=None; r['pred_equivalent']=False
    else:
        r['pred_equivalent']=False
# rebuild outputs
rows=[]
for m in MODELS:
    r=report['model_verification'][m]
    rows.append({'model':m,'joblib_exists':r.get('joblib_exists'),'joblib_size':r.get('joblib_size'),'keras_exists':r.get('keras_exists'),'keras_size':r.get('keras_size'),'fresh_process_exit':r.get('fresh_exit'),'fresh_n':r.get('fresh_n'),'saved_n':r.get('saved_n'),'max_abs_diff':r.get('max_abs_diff'),'pred_equivalent_1e-8':r.get('pred_equivalent')})
pd.DataFrame(rows).to_excel(V4/'final_v4_artifact_verification.xlsx', index=False)
all_exist=all(report['model_verification'][m].get('joblib_exists') and report['model_verification'][m].get('joblib_size',0)>0 for m in MODELS)
mlp_keras=report['model_verification']['MLP'].get('keras_exists') and report['model_verification']['MLP'].get('keras_size',0)>0
all_fresh=all(report['model_verification'][m].get('fresh_exit')==0 for m in MODELS)
all_eq=all(report['model_verification'][m].get('pred_equivalent') is True for m in MODELS)
rows_ok=report['checks']['pred_rows']==406
overlap_ok=report['checks']['no_participant_overlap']
reopen_ok=True
for f in [V4/'fold1_predictions.csv',V4/'fold1_metrics.json',V4/'selected_uv2_config.json',V4/'execution_manifest.json',V4/'checkpoint_manifest.json']:
    try:
        pd.read_csv(f) if f.suffix=='.csv' else json.loads(f.read_text(encoding='utf-8'))
    except Exception: reopen_ok=False
status='PASS' if all([all_exist,mlp_keras,all_fresh,all_eq,rows_ok,overlap_ok,reopen_ok]) else 'FAIL'
report['status']=status; report['generated']=datetime.datetime.now().isoformat(); report['verification_fix']='Aligned fresh/saved predictions by participant_id+eye before diff'
(V4/'final_v4_execution_manifest.json').write_text(json.dumps(report,indent=2,default=str),encoding='utf-8')
ck=json.loads((V4/'checkpoint_manifest.json').read_text(encoding='utf-8'))
ck['status']=status; ck['model_verification']=report['model_verification']
ck['files']={p.name:p.stat().st_size for p in [V4/'fold1_predictions.csv',V4/'fold1_metrics.json',V4/'selected_uv2_config.json',V4/'final_v4_verification_report.md',V4/'final_v4_artifact_verification.xlsx',V4/'final_v4_execution_manifest.json',V4/'checkpoint_manifest.json'] if p.exists()}
(V4/'checkpoint_manifest.json').write_text(json.dumps(ck,indent=2,default=str),encoding='utf-8')
lines=[f'# Final V4 Verification Report','',f'## Verdict: **{status}**','',
f'- Directory: `results/phase3_run1/confirmation_reg_fold1_v4/`',
f'- Scope: regression outer fold 1 only (233 train / 58 test eyes), seed 42, cutoff -0.50 D',
f'- Exit code: {(V4/"exit_code.txt").read_text().strip()}',
f'- Predictions rows: {report["checks"]["pred_rows"]} (expected 406)',
f'- Participant overlap: {report["checks"]["participant_overlap"]} (no overlap={overlap_ok})',
f'- All artifacts exist+nonzero: {all_exist and mlp_keras}',
f'- All fresh-process loads: {all_fresh}',
f'- All prediction diffs <= 1e-8 (aligned by participant_id+eye): {all_eq}',
f'- Required files reopen: {reopen_ok}',
'','## Per-model fresh-process verification','| Model | joblib | size | keras | fresh exit | n | max abs diff | <=1e-8 |','|---|---:|---:|---:|---:|---:|---:|---:|']
for m in MODELS:
    r=report['model_verification'][m]
    lines.append(f"| {m} | {r.get('joblib_exists')} | {r.get('joblib_size')} | {r.get('keras_exists','-')} | {r.get('fresh_exit')} | {r.get('fresh_n')} | {r.get('max_abs_diff')} | {r.get('pred_equivalent')} |")
lines+=['','## Required files','- fold1_predictions.csv, fold1_metrics.json, selected_uv2_config.json, checkpoint_manifest.json, final_v4_execution_manifest.json, final_v4_artifact_verification.xlsx, final_v4_verification_report.md',
'','## Restrictions honored','- No retraining/tuning/other folds/full Phase 3.','- No original dataset/model/architecture/cutoff changes.','- V1-V3 and prior diagnostics untouched; historical manifests not overwritten.']
(V4/'final_v4_verification_report.md').write_text('\n'.join(lines),encoding='utf-8')
print(status)
for m in MODELS:
    r=report['model_verification'][m]
    print(m,r['max_abs_diff'],r['pred_equivalent'])
