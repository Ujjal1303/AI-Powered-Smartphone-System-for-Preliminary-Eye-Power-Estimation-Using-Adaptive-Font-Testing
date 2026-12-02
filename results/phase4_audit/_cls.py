import warnings, json
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, average_precision_score, brier_score_loss, confusion_matrix
ROOT=Path.cwd(); P3=ROOT/'results/phase3_full_run1'; P4=ROOT/'results/phase4_audit'
pred=pd.read_csv(P3/'predictions/outer_test_predictions_all.csv')
cls=pred[pred.task=='cls'].copy()

def cls_metrics(y,predc,prob):
    y=np.asarray(y,int); predc=np.asarray(predc,int); prob=np.asarray(prob,float)
    tn,fp,fn,tp=confusion_matrix(y,predc,labels=[0,1]).ravel()
    return {
        'n':int(len(y)),
        'Accuracy':float(accuracy_score(y,predc)),
        'Precision':float(precision_score(y,predc,zero_division=0)),
        'Recall':float(recall_score(y,predc,zero_division=0)),
        'Sensitivity':float(tp/(tp+fn)) if (tp+fn) else np.nan,
        'Specificity':float(tn/(tn+fp)) if (tn+fp) else np.nan,
        'F1':float(f1_score(y,predc,zero_division=0)),
        'ROC_AUC':float(roc_auc_score(y,prob)) if len(np.unique(y))>1 else np.nan,
        'PR_AUC':float(average_precision_score(y,prob)) if len(np.unique(y))>1 else np.nan,
        'Brier':float(brier_score_loss(y,prob)),
        'tn':int(tn),'fp':int(fp),'fn':int(fn),'tp':int(tp)
    }

rows=[]
for model in sorted(cls.model.unique()):
    mdf=cls[cls.model==model]
    for fold in sorted(mdf.outer_fold.unique()):
        g=mdf[mdf.outer_fold==fold]
        r={'task':'cls','model':model,'level':'fold','fold':int(fold)}
        r.update(cls_metrics(g.y_true,g.y_pred,g.y_prob))
        rows.append(r)
    r={'task':'cls','model':model,'level':'pooled_oof','fold':'pooled'}
    r.update(cls_metrics(mdf.y_true,mdf.y_pred,mdf.y_prob))
    rows.append(r)

summary=[]
fold_df=pd.DataFrame([r for r in rows if r['level']=='fold'])
for model,g in fold_df.groupby('model'):
    s={'task':'cls','model':model}
    for c in ['Accuracy','Precision','Recall','Sensitivity','Specificity','F1','ROC_AUC','PR_AUC','Brier']:
        v=g[c].astype(float)
        s[f'{c}_fold_mean']=float(v.mean()); s[f'{c}_fold_std']=float(v.std(ddof=1)) if len(v)>1 else 0.0
    p=next(r for r in rows if r['model']==model and r['level']=='pooled_oof')
    for c in ['Accuracy','Precision','Recall','Sensitivity','Specificity','F1','ROC_AUC','PR_AUC','Brier','tn','fp','fn','tp']:
        s[f'{c}_pooled_oof']=p[c]
    summary.append(s)
sum_df=pd.DataFrame(summary)

# bootstrap participant-level
def boot_ci(vals, n=2000, seed=42, alpha=0.05):
    rng=np.random.default_rng(seed)
    vals=np.asarray(vals,float); vals=vals[np.isfinite(vals)]
    if len(vals)==0: return np.nan,np.nan,np.nan
    boots=[np.mean(rng.choice(vals,size=len(vals),replace=True)) for _ in range(n)]
    return float(np.mean(vals)), float(np.quantile(boots,alpha/2)), float(np.quantile(boots,1-alpha/2))

boot_rows=[]
for model in sorted(cls.model.unique()):
    mdf=cls[cls.model==model]
    ptab=mdf.groupby('participant_id').apply(lambda g: pd.Series({'Accuracy':accuracy_score(g.y_true,g.y_pred),'Brier':brier_score_loss(g.y_true,g.y_prob) if len(np.unique(g.y_true))>=1 else np.nan})).reset_index()
    ptab.to_csv(P4/'recalculated_metrics'/f'participant_cls_{model}.csv',index=False)
    for c in ['Accuracy','Brier']:
        mean,lo,hi=boot_ci(ptab[c].values)
        boot_rows.append({'task':'cls','model':model,'metric':c,'n_participants':int(ptab['participant_id'].nunique()),'mean':mean,'ci95_lo':lo,'ci95_hi':hi})
boot_df=pd.DataFrame(boot_rows)

pd.DataFrame(rows).to_csv(P4/'recalculated_metrics'/'classification_fold_and_pooled.csv',index=False)
sum_df.to_csv(P4/'recalculated_metrics'/'classification_summary.csv',index=False)
boot_df.to_csv(P4/'recalculated_metrics'/'classification_bootstrap_ci.csv',index=False)
with pd.ExcelWriter(P4/'recalculated_metrics'/'recalculated_classification_metrics.xlsx') as w:
    pd.DataFrame(rows).to_excel(w,'fold_and_pooled',index=False)
    sum_df.to_excel(w,'summary',index=False)
    boot_df.to_excel(w,'bootstrap_ci',index=False)

# baseline check
base=cls[cls.model=='Baseline_majority']
cm=confusion_matrix(base.y_true,base.y_pred,labels=[0,1])
base_check={'n':len(base),'cm_labels_0normal_1myopia':cm.tolist(),'y_true_counts':base.y_true.value_counts().to_dict(),'y_pred_counts':base.y_pred.value_counts().to_dict(),'prob_unique':sorted(base.y_prob.unique().tolist())}
(Path(P4/'recalculated_metrics'/'baseline_check.json')).write_text(json.dumps(base_check,indent=2),encoding='utf-8')
print(json.dumps(base_check))
