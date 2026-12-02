import json, sys, hashlib, datetime
from pathlib import Path
import pandas as pd, numpy as np, joblib
ROOT=Path.cwd(); P3=ROOT/'results/phase3_full_run1'; P5=ROOT/'results/phase5_deployment'
sys.path.insert(0,str(ROOT/'src'))
import phase3_full_run1 as p3
from config import FEATURE_COLS

# artifact inventory
rows=[]
for p in sorted((P5/'deployment_copy').rglob('*')):
    if p.is_file():
        h=hashlib.sha256(p.read_bytes()).hexdigest()
        rows.append({'path':str(p.relative_to(ROOT)).replace('\\','/'),'size':p.stat().st_size,'sha256':h})
inv=pd.DataFrame(rows)
inv.to_excel(P5/'deployment_artifact_inventory.xlsx',index=False)

# verify load and interface
checks=[]
df=p3.load_eye_data(); df_te=df[df.outer_fold==1].copy().reset_index(drop=True)
for task,model in [('reg','UV2'),('cls','Random_Forest'),('cls','UV2'),('reg','UV1'),('cls','UV1')]:
    for fold in range(1,6):
        p=P5/'deployment_copy/models'/f'fold{fold}'/task/f'{model}.joblib'
        rec={'task':task,'model':model,'fold':fold,'path':str(p.relative_to(ROOT)).replace('\\','/'),'size':p.stat().st_size}
        try:
            obj=joblib.load(p)
            rec['load_ok']=True
            rec['type']=type(obj).__name__
            rec['version']=obj.get('artifact_version') if isinstance(obj,dict) else None
            rec['feature_cols']=obj.get('feature_cols') if isinstance(obj,dict) else None
            # smoke predict
            if 'model' in obj:
                mdl=obj['model']
                if model=='UV1': X=df_te[['participant_id','eye']+FEATURE_COLS].copy()
                else:
                    extra=tuple(getattr(mdl,'extra_cols',())); extra_ff=bool(getattr(mdl,'extra_ff',False))
                    X,_=p3.prepare_uv_df(df_te,extra_cols=extra,extra_ff=extra_ff)
                full=mdl.predict_full(X)
                rec['predict_ok']=True; rec['pred_cols']=list(full.columns)
            elif 'wrapper' in obj:
                w=obj['wrapper']; Xraw=df_te[FEATURE_COLS].values.astype(float)
                tfm=w.get('transform') or w.get('preprocessor')
                if hasattr(tfm,'transform_scaled'): X=tfm.transform_scaled(Xraw)
                elif isinstance(tfm,dict) and 'preprocessor' in tfm: X=tfm['preprocessor'].transform_scaled(Xraw)
                elif isinstance(tfm,dict) and 'transform' in tfm:
                    t=tfm['transform']; X=t(Xraw)[1] if callable(t) else t.transform_scaled(Xraw)
                else: X=tfm(Xraw)[1]
                est=w['estimator']
                if task=='cls' and hasattr(est,'predict_proba'): pr=est.predict_proba(X)[:,1]
                else: pr=est.predict(X)
                rec['predict_ok']=True; rec['n_pred']=len(pr)
        except Exception as e:
            rec['load_ok']=False; rec['error']=str(e)
        checks.append(rec)
pd.DataFrame(checks).to_csv(P5/'deployment_copy/smoke_checks.csv',index=False)
print(pd.DataFrame(checks)[['task','model','fold','load_ok','predict_ok']].to_string(index=False))
