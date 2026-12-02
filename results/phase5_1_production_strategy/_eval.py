import json, sys, warnings, hashlib, traceback, datetime
from pathlib import Path
import numpy as np, pandas as pd, joblib
warnings.filterwarnings("ignore")
ROOT=Path.cwd(); OUT=ROOT/'results/phase5_1_production_strategy'; P5=ROOT/'results/phase5_deployment'
sys.path.insert(0,str(ROOT/'src'))
import phase3_full_run1 as p3
from config import FEATURE_COLS
df=p3.load_eye_data()

models=[('reg','UV2'),('cls','Random_Forest'),('cls','UV2')]
rows=[]
artifacts={}
for task,model in models:
    for fold in range(1,6):
        p=P5/'deployment_copy/models'/f'fold{fold}'/task/f'{model}.joblib'
        rec={'task':task,'model':model,'fold':fold,'path':str(p.relative_to(ROOT)).replace('\\','/'),'exists':p.exists(),'size':p.stat().st_size if p.exists() else 0}
        try:
            obj=joblib.load(p)
            rec['load_ok']=True; rec['artifact_version']=obj.get('artifact_version'); rec['feature_cols']=obj.get('feature_cols')
            rec['cutoff']=obj.get('cutoff'); rec['seed']=obj.get('seed')
            if 'model' in obj:
                mdl=obj['model']
                rec['model_class']=type(mdl).__name__
                rec['extra_cols']=list(getattr(mdl,'extra_cols',()))
                rec['extra_ff']=bool(getattr(mdl,'extra_ff',False))
                rec['use_fellow']=getattr(mdl,'use_fellow',None)
                rec['use_deltas']=getattr(mdl,'use_deltas',None)
                rec['meta_alpha']=getattr(mdl,'meta_alpha',None)
                rec['meta_kind']=getattr(mdl,'meta_kind',None)
                rec['learners']=list(getattr(mdl,'learners',()))
                rec['interval']=getattr(mdl,'interval',None)
                rec['band']=getattr(mdl,'band',None)
                rec['referral_width']=getattr(mdl,'referral_width',None)
                rec['disagree_quantile']=getattr(mdl,'disagree_quantile',None)
                rec['threshold_']=getattr(mdl,'threshold_',None)
            elif 'wrapper' in obj:
                w=obj['wrapper']
                est=w.get('estimator')
                rec['model_class']=type(est).__name__ if est is not None else 'wrapper'
                rec['wrapper_keys']=list(w.keys())
                rec['threshold_']=0.5 if task=='cls' else None
            artifacts[(task,model,fold)]=obj
            rec['reload_hash']=hashlib.sha256(p.read_bytes()).hexdigest()
        except Exception as e:
            rec['load_ok']=False; rec['error']=str(e)
        rows.append(rec)
comp=pd.DataFrame(rows)
comp.to_excel(OUT/'ensemble_compatibility_report.xlsx',index=False)

# compatibility checks
summary=[]
for task,model in models:
    sub=comp[(comp.task==task)&(comp.model==model)]
    s={'task':task,'model':model,'n_folds':len(sub),'all_load_ok':bool(sub['load_ok'].all())}
    s['feature_cols_uniform']=bool(sub['feature_cols'].astype(str).nunique()==1)
    s['model_class_uniform']=bool(sub['model_class'].astype(str).nunique()==1)
    for c in ['extra_cols','learners','use_fellow','use_deltas','meta_alpha','meta_kind','interval','band','referral_width','disagree_quantile']:
        if c in sub.columns: s[f'{c}_uniform']=bool(sub[c].astype(str).nunique()<=1)
    summary.append(s)
sumdf=pd.DataFrame(summary)
sumdf.to_csv(OUT/'compatibility_summary.csv',index=False)

# inference tests using non-clinical fixtures from existing data rows (already in dataset, not fabricated clinical records)
# use first participant both eyes as fixture source (existing data) and perturbations for invalid/missing tests
p1=df.sort_values(['participant_id','eye']).groupby('participant_id').filter(lambda g:len(g)==2)
fix_pid=int(p1['participant_id'].iloc[0])
fix=df[df.participant_id==fix_pid].copy().sort_values('eye').reset_index(drop=True)
other=df[df.participant_id!=fix_pid].copy()

test_rows=[]
def rec_test(name, ok, detail):
    test_rows.append({'test':name,'ok':bool(ok),'detail':str(detail)[:500]})

# helper predict
def predict_with_artifact(obj, task, model, Xdf):
    if 'model' in obj:
        mdl=obj['model']
        if model=='UV1': X=Xdf[['participant_id','eye']+FEATURE_COLS].copy()
        else:
            extra=tuple(getattr(mdl,'extra_cols',())); extra_ff=bool(getattr(mdl,'extra_ff',False))
            X,_=p3.prepare_uv_df(Xdf,extra_cols=extra,extra_ff=extra_ff)
        full=mdl.predict_full(X)
        if task=='reg':
            return full['sphere_pred'].values.astype(float), full
        else:
            return full['p_myopia'].values.astype(float), full
    else:
        w=obj['wrapper']; Xraw=Xdf[FEATURE_COLS].values.astype(float)
        tfm=w.get('transform') or w.get('preprocessor')
        if hasattr(tfm,'transform_scaled'): X=tfm.transform_scaled(Xraw)
        elif isinstance(tfm,dict) and 'preprocessor' in tfm: X=tfm['preprocessor'].transform_scaled(Xraw)
        elif isinstance(tfm,dict) and 'transform' in tfm:
            t=tfm['transform']; X=t(Xraw)[1] if callable(t) else t.transform_scaled(Xraw)
        else: X=tfm(Xraw)[1]
        est=w['estimator']
        if task=='cls' and hasattr(est,'predict_proba'): p=est.predict_proba(X)[:,1]
        else: p=est.predict(X)
        return np.asarray(p).reshape(-1).astype(float), None

# single eye and both eyes
for task,model in models:
    obj=artifacts[(task,model,1)]
    try:
        p_both,_=predict_with_artifact(obj,task,model,fix)
        rec_test(f'{task}/{model}/both_eyes', len(p_both)==2, {'n':len(p_both),'preds':p_both.tolist()})
    except Exception as e:
        rec_test(f'{task}/{model}/both_eyes', False, traceback.format_exc()[-300:])
    try:
        p_single,_=predict_with_artifact(obj,task,model,fix.iloc[[0]].copy())
        rec_test(f'{task}/{model}/single_eye', len(p_single)==1, {'pred':float(p_single[0])})
    except Exception as e:
        rec_test(f'{task}/{model}/single_eye', False, traceback.format_exc()[-300:])

# missing/invalid
bad=fix.iloc[[0]].copy(); bad.loc[bad.index[0],'age']=np.nan
for task,model in models:
    obj=artifacts[(task,model,1)]
    try:
        p,_=predict_with_artifact(obj,task,model,bad)
        rec_test(f'{task}/{model}/missing_age', np.all(np.isfinite(p)), {'pred':p.tolist(),'note':'model/preprocessor handled NaN'})
    except Exception as e:
        rec_test(f'{task}/{model}/missing_age', False, str(e)[:300])
bad2=fix.iloc[[0]].copy(); bad2.loc[bad2.index[0],'age']=-5
for task,model in models:
    obj=artifacts[(task,model,1)]
    try:
        p,_=predict_with_artifact(obj,task,model,bad2)
        rec_test(f'{task}/{model}/invalid_age_negative', np.all(np.isfinite(p)), {'pred':p.tolist(),'note':'numeric output returned; input validation should be added in backend'})
    except Exception as e:
        rec_test(f'{task}/{model}/invalid_age_negative', False, str(e)[:300])

# repeated and reload
for task,model in models:
    obj=artifacts[(task,model,1)]
    p1p,_=predict_with_artifact(obj,task,model,fix)
    p2p,_=predict_with_artifact(obj,task,model,fix)
    rec_test(f'{task}/{model}/repeat_deterministic', np.allclose(p1p,p2p,equal_nan=True), {'maxdiff':float(np.max(np.abs(p1p-p2p)))})
    pth=P5/'deployment_copy/models'/fold1'/task/f'{model}.joblib' # will fix below
