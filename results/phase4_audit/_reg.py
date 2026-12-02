import warnings, json, math
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, median_absolute_error
ROOT=Path.cwd(); P3=ROOT/'results/phase3_full_run1'; P4=ROOT/'results/phase4_audit'

pred=pd.read_csv(P3/'predictions/outer_test_predictions_all.csv')
reg=pred[pred.task=='reg'].copy()

def reg_metrics(y,p):
    y=np.asarray(y,float); p=np.asarray(p,float)
    err=p-y
    return {
        'n':int(len(y)),
        'MAE':float(mean_absolute_error(y,p)),
        'RMSE':float(np.sqrt(mean_squared_error(y,p))),
        'R2':float(r2_score(y,p)) if len(np.unique(y))>1 else np.nan,
        'MedianAE':float(median_absolute_error(y,p)),
        'within_0.25D':float(np.mean(np.abs(err)<=0.25)),
        'within_0.50D':float(np.mean(np.abs(err)<=0.50)),
    }

rows=[]
for model in sorted(reg.model.unique()):
    mdf=reg[reg.model==model]
    for fold in sorted(mdf.outer_fold.unique()):
        g=mdf[mdf.outer_fold==fold]
        r={'task':'reg','model':model,'level':'fold','fold':int(fold)}
        r.update(reg_metrics(g.y_true,g.y_pred))
        rows.append(r)
    # pooled OOF
    r={'task':'reg','model':model,'level':'pooled_oof','fold':'pooled'}
    r.update(reg_metrics(mdf.y_true,mdf.y_pred))
    rows.append(r)

# fold mean/std
summary=[]
fold_df=pd.DataFrame([r for r in rows if r['level']=='fold'])
for model,g in fold_df.groupby('model'):
    s={'task':'reg','model':model}
    for c in ['MAE','RMSE','R2','MedianAE','within_0.25D','within_0.50D']:
        v=g[c].astype(float)
        s[f'{c}_fold_mean']=float(v.mean())
        s[f'{c}_fold_std']=float(v.std(ddof=1)) if len(v)>1 else 0.0
    # pooled
    p=next(r for r in rows if r['model']==model and r['level']=='pooled_oof')
    for c in ['MAE','RMSE','R2','MedianAE','within_0.25D','within_0.50D']:
        s[f'{c}_pooled_oof']=p[c]
    summary.append(s)
sum_df=pd.DataFrame(summary)

# participant bootstrap
def boot_ci(vals, n=2000, seed=42, alpha=0.05):
    rng=np.random.default_rng(seed)
    vals=np.asarray(vals,float); vals=vals[np.isfinite(vals)]
    if len(vals)==0: return np.nan,np.nan,np.nan
    boots=[np.mean(rng.choice(vals,size=len(vals),replace=True)) for _ in range(n)]
    return float(np.mean(vals)), float(np.quantile(boots,alpha/2)), float(np.quantile(boots,1-alpha/2))

boot_rows=[]
for model in sorted(reg.model.unique()):
    mdf=reg[reg.model==model]
    ptab=mdf.groupby('participant_id').apply(lambda g: pd.Series(reg_metrics(g.y_true,g.y_pred))).reset_index()
    ptab.to_csv(P4/'recalculated_metrics'/f'participant_reg_{model}.csv',index=False)
    for c in ['MAE','RMSE','R2','MedianAE','within_0.25D','within_0.50D']:
        mean,lo,hi=boot_ci(ptab[c].values)
        boot_rows.append({'task':'reg','model':model,'metric':c,'n_participants':int(ptab['participant_id'].nunique()),'mean':mean,'ci95_lo':lo,'ci95_hi':hi})
boot_df=pd.DataFrame(boot_rows)

pd.DataFrame(rows).to_csv(P4/'recalculated_metrics'/'regression_fold_and_pooled.csv',index=False)
sum_df.to_csv(P4/'recalculated_metrics'/'regression_summary.csv',index=False)
boot_df.to_csv(P4/'recalculated_metrics'/'regression_bootstrap_ci.csv',index=False)
with pd.ExcelWriter(P4/'recalculated_metrics'/'recalculated_regression_metrics.xlsx') as w:
    pd.DataFrame(rows).to_excel(w,'fold_and_pooled',index=False)
    sum_df.to_excel(w,'summary',index=False)
    boot_df.to_excel(w,'bootstrap_ci',index=False)
print('ok')
