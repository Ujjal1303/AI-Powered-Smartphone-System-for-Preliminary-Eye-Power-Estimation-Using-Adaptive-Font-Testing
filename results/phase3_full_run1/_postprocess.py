import os, sys, json, math, warnings, traceback, subprocess, hashlib, datetime
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT=Path.cwd(); OUT=ROOT/"results/phase3_full_run1"
sys.path.insert(0,str(ROOT/"src"))
from config import FEATURE_COLS
import phase3_full_run1 as p3
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, median_absolute_error, accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, average_precision_score, brier_score_loss, confusion_matrix, roc_curve, precision_recall_curve
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns

pred_path=OUT/'predictions'/'outer_test_predictions_all.csv'
pred=pd.read_csv(pred_path)
pred['task']=pred['task'].astype(str); pred['model']=pred['model'].astype(str)
pred['outer_fold']=pred['outer_fold'].astype(int)
pred['participant_id']=pred['participant_id'].astype(int)

# verify basics
checks={}
checks['n_rows']=len(pred)
checks['expected_rows']=291*7*2  # 291 eyes * 7 models * 2 tasks? reg has 7 models, cls has 7 models
checks['tasks']=sorted(pred.task.unique())
checks['models_by_task']={t:sorted(pred[pred.task==t].model.unique()) for t in checks['tasks']}
checks['folds']=sorted(pred.outer_fold.unique())
checks['participants']=int(pred.participant_id.nunique())
# leakage
fa=pd.read_csv(ROOT/'results/phase2/fold_assignment.csv')
fa['participant_id']=fa['participant_id'].astype(int); fa['eye']=fa['eye'].astype(str).str.lower()
m=pred.merge(fa[['participant_id','eye','outer_fold']].rename(columns={'outer_fold':'assigned_fold'}), on=['participant_id','eye'], how='left')
checks['fold_mismatch']=int((m.outer_fold!=m.assigned_fold).sum())
# participant overlap per fold/task/model
overlaps=[]
for (task,model,fold),g in pred.groupby(['task','model','outer_fold']):
    tr_parts=set(fa[fa.outer_fold!=fold].participant_id)
    te_parts=set(g.participant_id)
    ov=tr_parts&te_parts
    if ov: overlaps.append({'task':task,'model':model,'fold':int(fold),'n':len(ov)})
checks['participant_overlaps']=overlaps

# metric helpers
def reg_metrics(y,p):
    y=np.asarray(y,float); p=np.asarray(p,float)
    return {'MAE':float(mean_absolute_error(y,p)),'RMSE':float(np.sqrt(mean_squared_error(y,p))),'R2':float(r2_score(y,p)) if len(np.unique(y))>1 else np.nan,'MedianAE':float(median_absolute_error(y,p)),'within_0.25D':float(np.mean(np.abs(y-p)<=0.25)),'within_0.50D':float(np.mean(np.abs(y-p)<=0.50))}

def cls_metrics(y,predc,prob):
    y=np.asarray(y,int); predc=np.asarray(predc,int); prob=np.asarray(prob,float)
    tn,fp,fn,tp=confusion_matrix(y,predc,labels=[0,1]).ravel()
    return {'Accuracy':float(accuracy_score(y,predc)),'Precision':float(precision_score(y,predc,zero_division=0)),'Recall':float(recall_score(y,predc,zero_division=0)),'Sensitivity':float(tp/(tp+fn)) if (tp+fn) else np.nan,'Specificity':float(tn/(tn+fp)) if (tn+fp) else np.nan,'F1':float(f1_score(y,predc,zero_division=0)),'ROC_AUC':float(roc_auc_score(y,prob)) if len(np.unique(y))>1 else np.nan,'PR_AUC':float(average_precision_score(y,prob)) if len(np.unique(y))>1 else np.nan,'Brier':float(brier_score_loss(y,prob)),'tn':int(tn),'fp':int(fp),'fn':int(fn),'tp':int(tp)}

# build fold metrics
rows=[]
for task in ['reg','cls']:
    tdf=pred[pred.task==task]
    for model in sorted(tdf.model.unique()):
        mdf=tdf[tdf.model==model]
        for fold in sorted(mdf.outer_fold.unique()):
            g=mdf[mdf.outer_fold==fold]
            if task=='reg': met=reg_metrics(g.y_true,g.y_pred)
            else: met=cls_metrics(g.y_true,g.y_pred,g.y_prob)
            rows.append({'task':task,'model':model,'outer_fold':int(fold),'n_eyes':len(g),'n_participants':g.participant_id.nunique(),**met})
        if task=='reg': met=reg_metrics(mdf.y_true,mdf.y_pred)
        else: met=cls_metrics(mdf.y_true,mdf.y_pred,mdf.y_prob)
        rows.append({'task':task,'model':model,'outer_fold':'pooled_outer_test','n_eyes':len(mdf),'n_participants':mdf.participant_id.nunique(),**met})
fold_df=pd.DataFrame(rows)
fold_df.to_csv(OUT/'metrics'/'metrics_by_fold_and_pooled.csv', index=False)
fold_df.to_csv(OUT/'tables'/'metrics_by_fold_and_pooled.csv', index=False)

# fold mean/std
agg=[]
for task in ['reg','cls']:
    tdf=fold_df[(fold_df.task==task)&(fold_df.outer_fold.astype(str)!='pooled_outer_test')]
    metric_cols=[c for c in tdf.columns if c not in ['task','model','outer_fold','n_eyes','n_participants','tn','fp','fn','tp']]
    for model,g in tdf.groupby('model'):
        r={'task':task,'model':model}
        for c in metric_cols:
            v=pd.to_numeric(g[c],errors='coerce')
            r[f'{c}_mean']=float(v.mean()); r[f'{c}_std']=float(v.std(ddof=1)) if len(v)>1 else 0.0
        agg.append(r)
agg_df=pd.DataFrame(agg)
agg_df.to_csv(OUT/'metrics'/'metrics_fold_mean_std.csv', index=False)
agg_df.to_csv(OUT/'tables'/'metrics_fold_mean_std.csv', index=False)

# participant-level + bootstrap
boot_rows=[]
pt_all={}
for task in ['reg','cls']:
    tdf=pred[pred.task==task].copy()
    pt=p3.participant_level_table(tdf, task)
    pt_all[task]=pt
    pt.to_csv(OUT/'tables'/f'participant_level_{task}.csv', index=False)
    key=['MAE','RMSE','R2','MedianAE','within_0.25D','within_0.50D'] if task=='reg' else ['Accuracy','Brier']
    for model,g in pt.groupby('model'):
        for mname in key:
            vals=pd.to_numeric(g[mname],errors='coerce').dropna().values
            mean,lo,hi=p3.bootstrap_ci(vals)
            boot_rows.append({'task':task,'model':model,'metric':mname,'n_participants':int(len(vals)),'mean':mean,'ci95_lo':lo,'ci95_hi':hi})
boot_df=pd.DataFrame(boot_rows)
boot_df.to_csv(OUT/'tables'/'participant_bootstrap_ci.csv', index=False)

# paired UV1 vs UV2
from scipy.stats import wilcoxon
paired=[]
for task in ['reg','cls']:
    pt=pt_all[task]
    u1=pt[pt.model=='UV1'].set_index('participant_id')
    u2=pt[pt.model=='UV2'].set_index('participant_id')
    ids=sorted(set(u1.index)&set(u2.index))
    metrics=['MAE','RMSE','R2','MedianAE','within_0.25D','within_0.50D'] if task=='reg' else ['Accuracy','Brier']
    for metric in metrics:
        a=u1.loc[ids,metric].astype(float).values; b=u2.loc[ids,metric].astype(float).values
        diff=a-b
        mean,lo,hi=p3.bootstrap_ci(diff)
        try:
            stat,pv=wilcoxon(a,b,zero_method='wilcox',correction=False,alternative='two-sided')
        except Exception:
            stat,pv=np.nan,np.nan
        # effect size r = z/sqrt(N) approximation not directly from wilcoxon; use paired rank-biserial-like via mean/std
        d = float(np.mean(diff)/(np.std(diff,ddof=1)+1e-12))
        paired.append({'task':task,'metric':metric,'n_participants':len(ids),'uv1_mean':float(np.mean(a)),'uv2_mean':float(np.mean(b)),'mean_diff_uv1_minus_uv2':mean,'ci95_lo':lo,'ci95_hi':hi,'wilcoxon_stat':float(stat) if stat==stat else np.nan,'wilcoxon_p':float(pv) if pv==pv else np.nan,'cohens_d_paired':d})
paired_df=pd.DataFrame(paired)
paired_df.to_csv(OUT/'tables'/'paired_uv1_vs_uv2.csv', index=False)
paired_df.to_csv(OUT/'metrics'/'paired_uv1_vs_uv2.csv', index=False)

# comparison tables
for task in ['reg','cls']:
    t=agg_df[agg_df.task==task].copy()
    t.to_csv(OUT/'tables'/f'model_comparison_{task}.csv', index=False)
    t.to_excel(OUT/'tables'/f'final_{"regression" if task=="reg" else "classification"}_comparison.xlsx', index=False)

# statistical/error/config tables
paired_df.to_excel(OUT/'tables'/'statistical_comparison.xlsx', index=False)
# participant error analysis
err_rows=[]
for task in ['reg','cls']:
    pt=pt_all[task]
    for _,r in pt.iterrows():
        err_rows.append(r.to_dict())
pd.DataFrame(err_rows).to_csv(OUT/'tables'/'participant_error_analysis.csv', index=False)
pd.DataFrame(err_rows).to_excel(OUT/'tables'/'participant_error_analysis.xlsx', index=False)

# dataset/fold tables
df=p3.load_eye_data()
ds_chars=df.groupby('participant_label_m050').agg(n_eyes=('eye','count'),n_participants=('participant_id','nunique')).reset_index()
ds_chars.to_csv(OUT/'tables'/'dataset_characteristics.csv', index=False)
fold_dist=df.groupby('outer_fold').agg(n_eyes=('eye','count'),n_participants=('participant_id','nunique'),myopia_eyes=('y_cls','sum')).reset_index()
fold_dist['normal_eyes']=fold_dist['n_eyes']-fold_dist['myopia_eyes']
fold_dist.to_csv(OUT/'tables'/'fold_distribution.csv', index=False)
# model config table
cfg_rows=[]
for task in ['reg','cls']:
    specs=p3.make_reg_models(gpu=True) if task=='reg' else p3.make_cls_models(gpu=True)
    for name,spec in specs.items():
        cfg_rows.append({'task':task,'model':name,'kind':spec.get('kind'),'params':json.dumps({k:v for k,v in spec.items() if k!='est'}, default=str),'estimator':str(spec.get('est',''))[:200]})
pd.DataFrame(cfg_rows).to_csv(OUT/'tables'/'model_configuration.csv', index=False)
with pd.ExcelWriter(OUT/'tables'/'research_tables.xlsx') as w:
    ds_chars.to_excel(w,'dataset_characteristics',index=False)
    fold_dist.to_excel(w,'fold_distribution',index=False)
    agg_df[agg_df.task=='reg'].to_excel(w,'regression_comparison',index=False)
    agg_df[agg_df.task=='cls'].to_excel(w,'classification_comparison',index=False)
    paired_df.to_excel(w,'uv1_vs_uv2',index=False)
    boot_df.to_excel(w,'bootstrap_ci',index=False)
    pd.DataFrame(cfg_rows).to_excel(w,'model_configuration',index=False)

# save checks
(OUT/'manifests'/'post_checks.json').write_text(json.dumps(checks,indent=2,default=str),encoding='utf-8')
def _json(o):
    if isinstance(o,(np.integer,)): return int(o)
    if isinstance(o,(np.floating,)): return float(o)
    if isinstance(o,(np.ndarray,)): return o.tolist()
    return str(o)
print(json.dumps({'ok':True,'checks':checks,'agg_rows':len(agg_df),'boot_rows':len(boot_df),'paired_rows':len(paired_df)}, default=_json))
