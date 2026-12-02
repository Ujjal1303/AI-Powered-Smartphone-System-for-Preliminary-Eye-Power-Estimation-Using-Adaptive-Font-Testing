import os, sys, json, hashlib, datetime, subprocess, shutil
from pathlib import Path
import numpy as np, pandas as pd, joblib

ROOT=Path.cwd()
V4=ROOT/'results/phase3_run1/confirmation_reg_fold1_v4'
SRC=ROOT/'src'
sys.path.insert(0,str(SRC))
os.chdir(ROOT)
import phase3_run1_train as p3
from config import FEATURE_COLS

MODELS=['Baseline_mean','Linear_Regression','Random_Forest','XGBoost','MLP','UV1','UV2']
tol=1e-8
report={'generated':datetime.datetime.now().isoformat(), 'status':'PENDING', 'checks':{}, 'models':{}}

art_dir=V4/'models'/'fold1'/'reg'
for m in MODELS:
    p=art_dir/(m+'.joblib')
    report['models'].setdefault(m,{})['joblib_exists']=p.exists()
    report['models'][m]['joblib_size']=p.stat().st_size if p.exists() else 0
    if m=='MLP':
        kp=art_dir/'MLP.keras'
        report['models'][m]['keras_exists']=kp.exists()
        report['models'][m]['keras_size']=kp.stat().st_size if kp.exists() else 0

worker=V4/'_verify_worker.py'
worker.write_text(r'''import os,sys,json
from pathlib import Path
import numpy as np,pandas as pd,joblib
ROOT=Path(sys.argv[1]); V4=Path(sys.argv[2]); model=sys.argv[3]; out=sys.argv[4]
sys.path.insert(0,str(ROOT/'src')); os.chdir(ROOT)
import phase3_run1_train as p3
from config import FEATURE_COLS

def artifact_predict(artifact_path, df_te, task='reg'):
    obj=joblib.load(artifact_path)
    if isinstance(obj,dict) and obj.get('artifact_version')=='v4':
        if 'model' in obj:
            mdl=obj['model']
            if hasattr(mdl,'predict_full'):
                if obj['model_name']=='UV1':
                    X=df_te[['participant_id','eye']+FEATURE_COLS].copy()
                else:
                    extra=tuple(getattr(mdl,'extra_cols',()))
                    extra_ff=bool(getattr(mdl,'extra_ff',False))
                    X,_=p3.prepare_uv_df(df_te,extra_cols=extra,extra_ff=extra_ff)
                full=mdl.predict_full(X)
                col='sphere_pred' if 'sphere_pred' in full.columns else ('pred_sphere' if 'pred_sphere' in full.columns else full.columns[0])
                return full[col].values.astype(float)
        if 'wrapper' in obj:
            w=obj['wrapper']
            if 'keras_path' in w:
                import tensorflow as tf
                kpath=Path(w.get('keras_abs_path') or (Path(artifact_path).parent/w['keras_path']))
                if not kpath.exists(): kpath=Path(artifact_path).parent/w['keras_path']
                km=tf.keras.models.load_model(kpath)
                Xraw=df_te[FEATURE_COLS].values.astype(float)
                tfm=w.get('transform') or w.get('preprocessor')
                if hasattr(tfm,'transform_scaled'): X=tfm.transform_scaled(Xraw)
                elif isinstance(tfm,dict) and 'preprocessor' in tfm: X=tfm['preprocessor'].transform_scaled(Xraw)
                elif isinstance(tfm,dict) and 'transform' in tfm:
                    t=tfm['transform']; X=t(Xraw)[1] if callable(t) else t.transform_scaled(Xraw)
                elif callable(tfm): X=tfm(Xraw)[1]
                else: raise TypeError(str(type(tfm)))
                return km.predict(X,verbose=0).reshape(-1).astype(float)
            if 'estimator' in w:
                est=w['estimator']; tfm=w.get('transform') or w.get('preprocessor')
                Xraw=df_te[FEATURE_COLS].values.astype(float)
                if hasattr(tfm,'transform_scaled'): X=tfm.transform_scaled(Xraw)
                elif isinstance(tfm,dict) and 'preprocessor' in tfm: X=tfm['preprocessor'].transform_scaled(Xraw)
                elif isinstance(tfm,dict) and 'transform' in tfm:
                    t=tfm['transform']; X=t(Xraw)[1] if callable(t) else t.transform_scaled(Xraw)
                elif callable(tfm): X=tfm(Xraw)[1]
                else: raise TypeError(str(type(tfm)))
                return est.predict(X).astype(float)
    raise ValueError('bad artifact')

df=p3.load_eye_data(); df_te=df[df.outer_fold==1].copy().reset_index(drop=True)
pred=artifact_predict(str(V4/'models'/'fold1'/'reg'/f'{model}.joblib'), df_te, 'reg')
np.save(out, pred)
print(json.dumps({'ok':True,'n':len(pred),'head':pred[:3].tolist()}))
''', encoding='utf-8')

saved=pd.read_csv(V4/'predictions/outer_test_predictions_all.csv')
saved_s=saved.sort_values(['model','participant_id','eye']).reset_index(drop=True)
for m in MODELS:
    rec=report['models'][m]
    npy=V4/f'_fresh_{m}.npy'
    if npy.exists(): npy.unlink()
    cmd=[sys.executable,str(worker),str(ROOT),str(V4),m,str(npy)]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=900)
    rec['fresh_exit']=r.returncode
    rec['fresh_stdout_tail']=r.stdout[-400:]
    rec['fresh_stderr_tail']=r.stderr[-800:]
    sm=saved[saved.model==m].sort_values(['participant_id','eye']).reset_index(drop=True)
    rec['saved_n']=int(len(sm))
    if r.returncode==0 and npy.exists():
        p=np.load(npy).astype(float)
        rec['fresh_n']=int(len(p))
        rec['max_abs_diff']=float(np.max(np.abs(p-sm['y_pred'].values.astype(float)))) if len(sm)==len(p) else None
        rec['pred_equivalent']=bool(rec['max_abs_diff'] is not None and rec['max_abs_diff']<=tol)
    else:
        rec['fresh_n']=None; rec['max_abs_diff']=None; rec['pred_equivalent']=False

report['checks']['pred_rows']=int(len(saved))
report['checks']['pred_rows_expected']=406
report['checks']['pred_models']=sorted(saved.model.unique().tolist())
report['checks']['pred_eyes']=int(saved[['participant_id','eye']].drop_duplicates().shape[0])
metrics_path=V4/'tables'/'metrics_by_fold_and_pooled.csv'
sel_path=V4/'tables'/'uv2_inner_selection_log.csv'
manifest_path=V4/'execution_manifest.json'
for name,p in [('fold1_metrics',metrics_path),('selected_uv2',sel_path),('old_manifest',manifest_path),('fold1_predictions',V4/'predictions/outer_test_predictions_all.csv')]:
    rec={'exists':p.exists()}
    if p.exists():
        try:
            if p.suffix=='.csv': d=pd.read_csv(p); rec['ok']=True; rec['rows']=len(d)
            elif p.suffix=='.json': json.loads(p.read_text(encoding='utf-8')); rec['ok']=True
        except Exception as e:
            rec['ok']=False; rec['error']=str(e)
    report['checks'][name]=rec

df=p3.load_eye_data(); tr=set(df[df.outer_fold!=1].participant_id); te=set(df[df.outer_fold==1].participant_id)
report['checks']['train_n']=int(len(df[df.outer_fold!=1])); report['checks']['test_n']=int(len(df[df.outer_fold==1]))
report['checks']['participant_overlap']=sorted(list(tr&te))
report['checks']['no_participant_overlap']=len(tr&te)==0

shutil.copy2(V4/'predictions/outer_test_predictions_all.csv', V4/'fold1_predictions.csv')
met=pd.read_csv(metrics_path)
f1=met[(met.task=='reg')&(met.outer_fold.astype(str)=='1')].copy()
(V4/'fold1_metrics.json').write_text(json.dumps(f1.to_dict(orient='records'),indent=2,default=str),encoding='utf-8')
sel=pd.read_csv(sel_path)
(V4/'selected_uv2_config.json').write_text(json.dumps(sel.iloc[0].to_dict(),indent=2,default=str) if len(sel) else '{}',encoding='utf-8')

rows=[]
for m in MODELS:
    r=report['models'][m]
    rows.append({'model':m,'joblib_exists':r.get('joblib_exists'),'joblib_size':r.get('joblib_size'),'keras_exists':r.get('keras_exists'),'keras_size':r.get('keras_size'),
                 'fresh_process_exit':r.get('fresh_exit'),'fresh_n':r.get('fresh_n'),'saved_n':r.get('saved_n'),'max_abs_diff':r.get('max_abs_diff'),'pred_equivalent_1e-8':r.get('pred_equivalent')})
pd.DataFrame(rows).to_excel(V4/'final_v4_artifact_verification.xlsx', index=False)

all_exist=all(report['models'][m].get('joblib_exists') and report['models'][m].get('joblib_size',0)>0 for m in MODELS)
mlp_keras=report['models']['MLP'].get('keras_exists') and report['models']['MLP'].get('keras_size',0)>0
all_fresh=all(report['models'][m].get('fresh_exit')==0 for m in MODELS)
all_eq=all(report['models'][m].get('pred_equivalent') is True for m in MODELS)
rows_ok=report['checks']['pred_rows']==406
overlap_ok=report['checks']['no_participant_overlap']
reopen_ok=True
for f in [V4/'fold1_predictions.csv',V4/'fold1_metrics.json',V4/'selected_uv2_config.json',V4/'execution_manifest.json']:
    try:
        if f.suffix=='.csv': pd.read_csv(f)
        else: json.loads(f.read_text(encoding='utf-8'))
    except Exception:
        reopen_ok=False
status='PASS' if all([all_exist,mlp_keras,all_fresh,all_eq,rows_ok,overlap_ok,reopen_ok]) else 'FAIL'
report['status']=status

final_manifest={
 'generated':datetime.datetime.now().isoformat(),'status':status,
 'type':'phase3_v4_regression_fold1_confirmation_single_fold_only',
 'seed':42,'cutoff':-0.50,'task':'reg','outer_fold':1,
 'n_train_eyes':int(report['checks']['train_n']),'n_test_eyes':int(report['checks']['test_n']),
 'models':MODELS,'checks':report['checks'],'model_verification':report['models'],
 'note':'This manifest describes only regression outer fold 1 confirmation V4. It does not represent full Phase 3 nested CV.'
}
(V4/'final_v4_execution_manifest.json').write_text(json.dumps(final_manifest,indent=2,default=str),encoding='utf-8')
ck={'generated':datetime.datetime.now().isoformat(),'status':status,'type':'single_fold_confirmation_v4','seed':42,'cutoff':-0.50,'task':'reg','outer_fold':1,
    'n_train_eyes':int(report['checks']['train_n']),'n_test_eyes':int(report['checks']['test_n']),'no_participant_overlap':overlap_ok,'pred_rows':int(report['checks']['pred_rows']),
    'model_verification':report['models'],
    'files':{p.name:p.stat().st_size for p in [V4/'fold1_predictions.csv',V4/'fold1_metrics.json',V4/'selected_uv2_config.json',V4/'final_v4_verification_report.md',V4/'final_v4_artifact_verification.xlsx',V4/'final_v4_execution_manifest.json'] if p.exists()}}
(V4/'checkpoint_manifest.json').write_text(json.dumps(ck,indent=2,default=str),encoding='utf-8')

lines=[f'# Final V4 Verification Report','',f'## Verdict: **{status}**','',
f'- Directory: `results/phase3_run1/confirmation_reg_fold1_v4/`',
f'- Scope: regression outer fold 1 only (233 train / 58 test eyes), seed 42, cutoff -0.50 D',
f'- Exit code: {(V4/"exit_code.txt").read_text().strip() if (V4/"exit_code.txt").exists() else "MISSING"}',
f'- Predictions rows: {report["checks"]["pred_rows"]} (expected 406)',
f'- Participant overlap: {report["checks"]["participant_overlap"]} (no overlap={overlap_ok})',
f'- All artifacts exist+nonzero: {all_exist and mlp_keras}',
f'- All fresh-process loads: {all_fresh}',
f'- All prediction diffs <= 1e-8: {all_eq}',
f'- Required files reopen: {reopen_ok}',
'','## Per-model fresh-process verification','| Model | joblib | size | keras | fresh exit | n | max abs diff | <=1e-8 |','|---|---:|---:|---:|---:|---:|---:|---:|']
for m in MODELS:
    r=report['models'][m]
    lines.append(f"| {m} | {r.get('joblib_exists')} | {r.get('joblib_size')} | {r.get('keras_exists','-')} | {r.get('fresh_exit')} | {r.get('fresh_n')} | {r.get('max_abs_diff')} | {r.get('pred_equivalent')} |")
lines+=['','## Required files','- fold1_predictions.csv, fold1_metrics.json, selected_uv2_config.json, checkpoint_manifest.json, final_v4_execution_manifest.json, final_v4_artifact_verification.xlsx, final_v4_verification_report.md',
'','## Restrictions honored','- No retraining/tuning/other folds/full Phase 3.','- No original dataset/model/architecture/cutoff changes.','- V1-V3 and prior diagnostics untouched; historical manifests not overwritten.']
(V4/'final_v4_verification_report.md').write_text('\n'.join(lines),encoding='utf-8')
# update checkpoint with report size now present
ck2=json.loads((V4/'checkpoint_manifest.json').read_text(encoding='utf-8'))
ck2['files']={p.name:p.stat().st_size for p in [V4/'fold1_predictions.csv',V4/'fold1_metrics.json',V4/'selected_uv2_config.json',V4/'final_v4_verification_report.md',V4/'final_v4_artifact_verification.xlsx',V4/'final_v4_execution_manifest.json',V4/'checkpoint_manifest.json'] if p.exists()}
(V4/'checkpoint_manifest.json').write_text(json.dumps(ck2,indent=2,default=str),encoding='utf-8')
print(status)
for m in MODELS:
    r=report['models'][m]
    print(m,r.get('fresh_exit'),r.get('max_abs_diff'),r.get('pred_equivalent'))
