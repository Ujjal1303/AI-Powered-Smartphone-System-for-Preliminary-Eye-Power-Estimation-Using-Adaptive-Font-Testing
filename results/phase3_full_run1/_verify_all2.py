import json, os, sys, subprocess, datetime, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT=Path.cwd(); OUT=ROOT/'results/phase3_full_run1'
sys.path.insert(0,str(ROOT/'src'))
import phase3_full_run1 as p3
from config import FEATURE_COLS

pred=pd.read_csv(OUT/'predictions'/'outer_test_predictions_all.csv')
pred['outer_fold']=pred['outer_fold'].astype(int)
df=p3.load_eye_data()
models_reg=['Baseline_mean','Linear_Regression','Random_Forest','XGBoost','MLP','UV1','UV2']
models_cls=['Baseline_majority','Logistic_Regression','Random_Forest','XGBoost','MLP','UV1','UV2']
worker=OUT/'_verify_art_worker2.py'
worker.write_text(r'''import os,sys,json
from pathlib import Path
import numpy as np,pandas as pd,joblib
ROOT=Path(sys.argv[1]); outdir=Path(sys.argv[2]); task=sys.argv[3]; fold=int(sys.argv[4]); model=sys.argv[5]
sys.path.insert(0,str(ROOT/'src')); os.chdir(ROOT)
import phase3_full_run1 as p3
from config import FEATURE_COLS
df=p3.load_eye_data(); df_te=df[df.outer_fold==fold].copy().reset_index(drop=True)
art=outdir/'models'/f'fold{fold}'/task/f'{model}.joblib'
obj=joblib.load(art)
if isinstance(obj,dict) and obj.get('artifact_version')=='v4':
    if 'model' in obj:
        mdl=obj['model']
        if model=='UV1': X=df_te[['participant_id','eye']+FEATURE_COLS].copy()
        else:
            extra=tuple(getattr(mdl,'extra_cols',()))
            extra_ff=bool(getattr(mdl,'extra_ff',False))
            X,_=p3.prepare_uv_df(df_te,extra_cols=extra,extra_ff=extra_ff)
        full=mdl.predict_full(X)
        if task=='reg':
            col='sphere_pred' if 'sphere_pred' in full.columns else ('pred_sphere' if 'pred_sphere' in full.columns else full.columns[0])
            pred=full[col].values.astype(float)
        else:
            if 'p_myopia' in full.columns: pred=full['p_myopia'].values.astype(float)
            elif 'y_prob' in full.columns: pred=full['y_prob'].values.astype(float)
            else:
                col=[c for c in full.columns if 'prob' in c.lower() or c.lower().startswith('p_')]
                pred=full[col[0]].values.astype(float) if col else full.iloc[:,0].values.astype(float)
    elif 'wrapper' in obj:
        w=obj['wrapper']
        Xraw=df_te[FEATURE_COLS].values.astype(float)
        tfm=w.get('transform') or w.get('preprocessor')
        if hasattr(tfm,'transform_scaled'): X=tfm.transform_scaled(Xraw)
        elif isinstance(tfm,dict) and 'preprocessor' in tfm: X=tfm['preprocessor'].transform_scaled(Xraw)
        elif isinstance(tfm,dict) and 'transform' in tfm:
            t=tfm['transform']; X=t(Xraw)[1] if callable(t) else t.transform_scaled(Xraw)
        elif callable(tfm): X=tfm(Xraw)[1]
        else: raise TypeError(str(type(tfm)))
        if 'keras_path' in w:
            import tensorflow as tf
            kpath=Path(w.get('keras_abs_path') or (art.parent/w['keras_path']))
            if not kpath.exists(): kpath=art.parent/w['keras_path']
            km=tf.keras.models.load_model(kpath)
            pred=km.predict(X,verbose=0).reshape(-1).astype(float)
        else:
            est=w['estimator']
            if task=='cls' and hasattr(est,'predict_proba'):
                pred=est.predict_proba(X)[:,1].astype(float)
            else:
                pred=est.predict(X).reshape(-1).astype(float)
    else: raise ValueError('bad')
else: raise ValueError('not v4')
np.save(sys.argv[6], pred)
print(len(pred))
''', encoding='utf-8')

art_rows=[]
for task, models in [('reg',models_reg),('cls',models_cls)]:
    for fold in range(1,6):
        df_te=df[df.outer_fold==fold].copy().reset_index(drop=True)
        for model in models:
            art=OUT/'models'/f'fold{fold}'/task/f'{model}.joblib'
            row={'task':task,'fold':fold,'model':model,'exists':art.exists(),'size':art.stat().st_size if art.exists() else 0}
            if model=='MLP':
                kp=art.with_suffix('.keras'); row['keras_exists']=kp.exists(); row['keras_size']=kp.stat().st_size if kp.exists() else 0
            npy=OUT/f'_v2_{task}_{fold}_{model}.npy'
            if npy.exists(): npy.unlink()
            cmd=[sys.executable,str(worker),str(ROOT),str(OUT),task,str(fold),model,str(npy)]
            r=subprocess.run(cmd,capture_output=True,text=True,timeout=1200)
            row['fresh_exit']=r.returncode
            if r.returncode==0 and npy.exists():
                p=np.load(npy).astype(float)
                row['fresh_n']=int(len(p))
                sub=pred[(pred.task==task)&(pred.outer_fold==fold)&(pred.model==model)].set_index(['participant_id','eye'])
                key=list(zip(df_te.participant_id.astype(int),df_te.eye.astype(str)))
                saved=sub.loc[key,'y_pred' if task=='reg' else 'y_prob'].values.astype(float)
                row['max_abs_diff']=float(np.max(np.abs(p-saved))) if len(p)==len(saved) else None
                row['equivalent_1e8']=bool(row['max_abs_diff'] is not None and row['max_abs_diff']<=1e-8)
            else:
                row['fresh_n']=None; row['max_abs_diff']=None; row['equivalent_1e8']=False
                row['stderr_tail']=r.stderr[-500:]
            art_rows.append(row)
            print(task,fold,model,row.get('fresh_exit'),row.get('max_abs_diff'),row.get('equivalent_1e8'))
art_df=pd.DataFrame(art_rows)
art_df.to_csv(OUT/'manifests'/'artifact_verification.csv', index=False)
art_df.to_excel(OUT/'manifests'/'artifact_verification.xlsx', index=False)
print('SUMMARY',bool(art_df['exists'].all()),bool((art_df['fresh_exit']==0).all()),bool(art_df['equivalent_1e8'].fillna(False).all()),len(art_df))
