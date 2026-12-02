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
rows=[]; artifacts={}
for task,model in models:
    for fold in range(1,6):
        p=P5/'deployment_copy/models'/f'fold{fold}'/task/f'{model}.joblib'
        rec={'task':task,'model':model,'fold':fold,'path':str(p.relative_to(ROOT)).replace('\\','/'),'exists':p.exists(),'size':p.stat().st_size if p.exists() else 0}
        try:
            obj=joblib.load(p)
            rec['load_ok']=True; rec['artifact_version']=obj.get('artifact_version'); rec['feature_cols']=';'.join(obj.get('feature_cols',[]))
            rec['cutoff']=obj.get('cutoff'); rec['seed']=obj.get('seed')
            if 'model' in obj:
                mdl=obj['model']
                rec['model_class']=type(mdl).__name__
                rec['extra_cols']=';'.join([str(x) for x in getattr(mdl,'extra_cols',())])
                rec['extra_ff']=bool(getattr(mdl,'extra_ff',False))
                rec['use_fellow']=getattr(mdl,'use_fellow',None)
                rec['use_deltas']=getattr(mdl,'use_deltas',None)
                rec['meta_alpha']=getattr(mdl,'meta_alpha',None)
                rec['meta_kind']=getattr(mdl,'meta_kind',None)
                rec['learners']=';'.join([str(x) for x in getattr(mdl,'learners',())])
                rec['interval']=getattr(mdl,'interval',None)
                rec['band']=getattr(mdl,'band',None)
                rec['referral_width']=getattr(mdl,'referral_width',None)
                rec['disagree_quantile']=getattr(mdl,'disagree_quantile',None)
                rec['threshold_']=getattr(mdl,'threshold_',None)
            elif 'wrapper' in obj:
                w=obj['wrapper']; est=w.get('estimator')
                rec['model_class']=type(est).__name__ if est is not None else 'wrapper'
                rec['wrapper_keys']=';'.join(w.keys())
                rec['threshold_']=0.5 if task=='cls' else None
            artifacts[(task,model,fold)]=obj
        except Exception as e:
            rec['load_ok']=False; rec['error']=str(e)
        rows.append(rec)
pd.DataFrame(rows).to_excel(OUT/'ensemble_compatibility_report.xlsx',index=False)

# inference fixtures (existing dataset rows, not fabricated clinical records)
p1=df.sort_values(['participant_id','eye']).groupby('participant_id').filter(lambda g:len(g)==2)
fix_pid=int(p1['participant_id'].iloc[0])
fix=df[df.participant_id==fix_pid].copy().sort_values('eye').reset_index(drop=True)

def predict_with_artifact(obj, task, model, Xdf):
    if 'model' in obj:
        mdl=obj['model']
        if model=='UV1': X=Xdf[['participant_id','eye']+FEATURE_COLS].copy()
        else:
            extra=tuple(getattr(mdl,'extra_cols',())); extra_ff=bool(getattr(mdl,'extra_ff',False))
            X,_=p3.prepare_uv_df(Xdf,extra_cols=extra,extra_ff=extra_ff)
        full=mdl.predict_full(X)
        if task=='reg': return full['sphere_pred'].values.astype(float), full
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

test_rows=[]
def rec_test(name, ok, detail):
    test_rows.append({'test':name,'ok':bool(ok),'detail':str(detail)[:500]})

for task,model in models:
    obj=artifacts[(task,model,1)]
    try:
        p_both,_=predict_with_artifact(obj,task,model,fix)
        rec_test(f'{task}/{model}/both_eyes', len(p_both)==2, {'n':len(p_both),'preds':[float(x) for x in p_both]})
    except Exception as e:
        rec_test(f'{task}/{model}/both_eyes', False, traceback.format_exc()[-300:])
    try:
        p_single,_=predict_with_artifact(obj,task,model,fix.iloc[[0]].copy())
        rec_test(f'{task}/{model}/single_eye', len(p_single)==1, {'pred':float(p_single[0])})
    except Exception as e:
        rec_test(f'{task}/{model}/single_eye', False, traceback.format_exc()[-300:])

bad=fix.iloc[[0]].copy(); bad.loc[bad.index[0],'age']=np.nan
for task,model in models:
    obj=artifacts[(task,model,1)]
    try:
        p,_=predict_with_artifact(obj,task,model,bad)
        rec_test(f'{task}/{model}/missing_age_nan', np.all(np.isfinite(p)), {'pred':[float(x) for x in p],'note':'numeric output; backend should validate'})
    except Exception as e:
        rec_test(f'{task}/{model}/missing_age_nan', False, str(e)[:300])

bad2=fix.iloc[[0]].copy(); bad2.loc[bad2.index[0],'age']=-5
for task,model in models:
    obj=artifacts[(task,model,1)]
    try:
        p,_=predict_with_artifact(obj,task,model,bad2)
        rec_test(f'{task}/{model}/invalid_age_negative', np.all(np.isfinite(p)), {'pred':[float(x) for x in p],'note':'numeric output; backend must reject invalid range'})
    except Exception as e:
        rec_test(f'{task}/{model}/invalid_age_negative', False, str(e)[:300])

for task,model in models:
    obj=artifacts[(task,model,1)]
    p1p,_=predict_with_artifact(obj,task,model,fix)
    p2p,_=predict_with_artifact(obj,task,model,fix)
    rec_test(f'{task}/{model}/repeat_deterministic', np.allclose(p1p,p2p,equal_nan=True), {'maxdiff':float(np.max(np.abs(p1p-p2p)))})
    pth=P5/'deployment_copy/models'/'fold1'/task/f'{model}.joblib'
    obj2=joblib.load(pth)
    p3p,_=predict_with_artifact(obj2,task,model,fix)
    rec_test(f'{task}/{model}/reload_consistency', np.allclose(p1p,p3p,equal_nan=True), {'maxdiff':float(np.max(np.abs(p1p-p3p)))})

# cutoff boundary
for model in ['Random_Forest','UV2']:
    obj=artifacts[('cls',model,1)]
    p,_=predict_with_artifact(obj,'cls',model,fix)
    labels=(p>=0.5).astype(int) if model=='Random_Forest' else (p>=float(getattr(obj.get('model',obj), 'threshold_',0.5))).astype(int)
    rec_test(f'cls/{model}/cutoff_boundary_report', True, {'probs':[float(x) for x in p],'labels':labels.tolist(),'note':'classification cutoff is -0.50D at label definition; prob threshold is model-specific for cls prob'})

# ensemble aggregation test (mean across folds) for compatible models
for task,model in models:
    preds=[]
    for fold in range(1,6):
        p,_=predict_with_artifact(artifacts[(task,model,fold)],task,model,fix)
        preds.append(p)
    P=np.stack(preds)
    mean=P.mean(axis=0); std=P.std(axis=0)
    rec_test(f'{task}/{model}/fold_ensemble_mean', np.all(np.isfinite(mean)), {'mean':[float(x) for x in mean],'std':[float(x) for x in std],'note':'mean of fold predictions; only valid because fold configs compatible'})

pd.DataFrame(test_rows).to_csv(OUT/'inference_tests.csv',index=False)
print(pd.DataFrame(test_rows)[['test','ok']].to_string(index=False))
