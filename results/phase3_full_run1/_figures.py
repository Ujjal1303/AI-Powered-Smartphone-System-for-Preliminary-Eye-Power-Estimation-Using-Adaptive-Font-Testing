import json, os, warnings, traceback, datetime, hashlib
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import roc_curve, precision_recall_curve, confusion_matrix
from sklearn.calibration import calibration_curve

ROOT=Path.cwd(); OUT=ROOT/'results/phase3_full_run1'
FIG=OUT/'figures'; FIG.mkdir(parents=True, exist_ok=True)
TAB=OUT/'tables'; REP=OUT/'reports'; MAN=OUT/'manifests'
sys_path=str(ROOT/'src')
import sys
if sys_path not in sys.path: sys.path.insert(0,sys_path)
import phase3_full_run1 as p3
from config import FEATURE_COLS

pred=pd.read_csv(OUT/'predictions'/'outer_test_predictions_all.csv')
pred['outer_fold']=pred['outer_fold'].astype(int)
pred['participant_id']=pred['participant_id'].astype(int)
df=p3.load_eye_data()
agg=pd.read_csv(OUT/'tables'/'metrics_fold_mean_std.csv')
boot=pd.read_csv(OUT/'tables'/'participant_bootstrap_ci.csv')
paired=pd.read_csv(OUT/'tables'/'paired_uv1_vs_uv2.csv')
fold_df=pd.read_csv(OUT/'tables'/'metrics_by_fold_and_pooled.csv')

sns.set_theme(style='whitegrid', context='paper')
plt.rcParams.update({'figure.dpi':200,'savefig.dpi':300,'font.size':10})

index=[]

def savefig(name, caption, n):
    p_png=FIG/f'{name}.png'; p_pdf=FIG/f'{name}.pdf'
    plt.tight_layout(); plt.savefig(p_png, bbox_inches='tight'); plt.savefig(p_pdf, bbox_inches='tight'); plt.close()
    index.append({'figure':name,'png':str(p_png.relative_to(ROOT)),'pdf':str(p_pdf.relative_to(ROOT)),'caption':caption,'n':n})

# 1 dataset/participant distribution
folds=sorted(df.outer_fold.unique())
counts=df.groupby('outer_fold').agg(n_eyes=('eye','count'),n_participants=('participant_id','nunique')).reset_index()
fig,ax=plt.subplots(figsize=(7,4))
x=np.arange(len(counts))
ax.bar(x-0.2,counts['n_participants'],width=0.4,label='Participants')
ax.bar(x+0.2,counts['n_eyes'],width=0.4,label='Eyes')
ax.set_xticks(x); ax.set_xticklabels(counts['outer_fold'].astype(str))
ax.set_xlabel('Outer fold'); ax.set_ylabel('Count'); ax.set_title('Participant and eye distribution by outer fold')
ax.legend()
savefig('01_fold_participant_eye_distribution','Participant and eye counts per outer fold (MAX_VALID_INDEPENDENT).',f"participants={df.participant_id.nunique()}, eyes={len(df)}")

# 2 myopia vs normal
cls_counts=df.groupby(['outer_fold','y_cls']).size().unstack(fill_value=0).rename(columns={0:'Normal',1:'Myopia'})
fig,ax=plt.subplots(figsize=(7,4))
cls_counts.plot(kind='bar', ax=ax)
ax.set_xlabel('Outer fold'); ax.set_ylabel('Eyes'); ax.set_title('Myopia vs normal eye distribution by fold (cutoff -0.50 D)')
savefig('02_myopia_normal_distribution','Myopia (sphere <= -0.50 D) vs normal eye counts by outer fold.',f"eyes={len(df)}, myopia={int(df.y_cls.sum())}, normal={int((1-df.y_cls).sum())}")

# 3 sphere histogram
fig,ax=plt.subplots(figsize=(7,4))
ax.hist(df['sphere'].dropna(), bins=30, edgecolor='black')
ax.axvline(-0.5, color='red', linestyle='--', label='Myopia cutoff -0.50 D')
ax.set_xlabel('Sphere (D)'); ax.set_ylabel('Number of eyes'); ax.set_title('Sphere power distribution'); ax.legend()
savefig('03_sphere_histogram','Histogram of eye-level sphere power with -0.50 D cutoff.',f"eyes={df['sphere'].notna().sum()}")

# 4 age histogram
age=df.groupby('participant_id')['age'].first().dropna()
fig,ax=plt.subplots(figsize=(7,4))
ax.hist(age, bins=20, edgecolor='black')
ax.set_xlabel('Age (years)'); ax.set_ylabel('Participants'); ax.set_title('Age distribution (participant-level)')
savefig('04_age_histogram','Participant-level age distribution.',f"participants={age.shape[0]}")

# 5 feature correlation
corr=df[list(FEATURE_COLS)+['sphere']].corr()
fig,ax=plt.subplots(figsize=(10,8))
sns.heatmap(corr, cmap='coolwarm', center=0, ax=ax)
ax.set_title('Eye-level feature correlation heatmap')
savefig('05_feature_correlation_heatmap','Correlation heatmap for baseline features and sphere.',f"eyes={len(df)}")

# 6 predicted vs actual by model (reg)
reg=pred[pred.task=='reg']
models=sorted(reg.model.unique())
n=len(models); cols=3; rows=(n+cols-1)//cols
fig,axes=plt.subplots(rows,cols,figsize=(12,4*rows))
axes=np.array(axes).reshape(-1)
for i,mn in enumerate(models):
    g=reg[reg.model==mn]
    ax=axes[i]
    ax.scatter(g.y_true,g.y_pred,s=12,alpha=0.6)
    lims=[min(g.y_true.min(),g.y_pred.min()), max(g.y_true.max(),g.y_pred.max())]
    ax.plot(lims,lims,'r--',linewidth=1)
    ax.set_title(mn); ax.set_xlabel('Actual sphere (D)'); ax.set_ylabel('Predicted sphere (D)')
for j in range(i+1,len(axes)): axes[j].axis('off')
fig.suptitle('Predicted vs actual sphere by regression model (outer-test OOF)')
savefig('06_pred_vs_actual_regression','Out-of-fold predicted vs actual sphere for each regression model.',f"eyes={reg[['participant_id','eye']].drop_duplicates().shape[0]}, models={len(models)}")

# 7 residual distribution
fig,axes=plt.subplots(rows,cols,figsize=(12,4*rows))
axes=np.array(axes).reshape(-1)
for i,mn in enumerate(models):
    g=reg[reg.model==mn]; res=g.y_pred-g.y_true
    ax=axes[i]; ax.hist(res,bins=25,edgecolor='black'); ax.axvline(0,color='red',linestyle='--'); ax.set_title(mn); ax.set_xlabel('Residual (D)'); ax.set_ylabel('Count')
for j in range(i+1,len(axes)): axes[j].axis('off')
fig.suptitle('Regression residual distributions (outer-test OOF)')
savefig('07_residual_distributions','Residual distributions for regression models.',f"eyes={reg[['participant_id','eye']].drop_duplicates().shape[0]}")

# 8 error distribution absolute
fig,axes=plt.subplots(rows,cols,figsize=(12,4*rows))
axes=np.array(axes).reshape(-1)
for i,mn in enumerate(models):
    g=reg[reg.model==mn]; err=np.abs(g.y_pred-g.y_true)
    ax=axes[i]; ax.hist(err,bins=25,edgecolor='black'); ax.set_title(mn); ax.set_xlabel('Absolute error (D)'); ax.set_ylabel('Count')
for j in range(i+1,len(axes)): axes[j].axis('off')
fig.suptitle('Absolute error distributions (outer-test OOF)')
savefig('08_absolute_error_distributions','Absolute error distributions for regression models.',f"eyes={reg[['participant_id','eye']].drop_duplicates().shape[0]}")

# 9 MAE comparison
reg_agg=agg[agg.task=='reg'].copy()
fig,ax=plt.subplots(figsize=(8,4))
ax.bar(reg_agg['model'], reg_agg['MAE_mean'], yerr=reg_agg['MAE_std'], capsize=4)
ax.set_ylabel('MAE (D)'); ax.set_title('Regression MAE by model (fold mean ± SD)'); ax.tick_params(axis='x', rotation=25)
savefig('09_regression_mae_comparison','Outer-fold MAE mean and standard deviation by regression model.',f"folds=5, eyes={reg[['participant_id','eye']].drop_duplicates().shape[0]}")

# 10 R2 comparison
fig,ax=plt.subplots(figsize=(8,4))
ax.bar(reg_agg['model'], reg_agg['R2_mean'], yerr=reg_agg['R2_std'], capsize=4)
ax.set_ylabel('R²'); ax.set_title('Regression R² by model (fold mean ± SD)'); ax.tick_params(axis='x', rotation=25)
savefig('10_regression_r2_comparison','Outer-fold R² mean and standard deviation by regression model.',f"folds=5, eyes={reg[['participant_id','eye']].drop_duplicates().shape[0]}")

# 11 ROC curves
cls=pred[pred.task=='cls']
fig,ax=plt.subplots(figsize=(7,6))
for mn in sorted(cls.model.unique()):
    g=cls[cls.model==mn]
    fpr,tpr,_=roc_curve(g.y_true,g.y_prob)
    auc=np.trapz(tpr,fpr)
    ax.plot(fpr,tpr,label=f'{mn} (AUC={auc:.3f})')
ax.plot([0,1],[0,1],'k--',linewidth=1); ax.set_xlabel('False positive rate'); ax.set_ylabel('True positive rate'); ax.set_title('ROC curves (outer-test OOF)'); ax.legend(fontsize=8)
savefig('11_roc_curves','Out-of-fold ROC curves for classification models.',f"eyes={cls[['participant_id','eye']].drop_duplicates().shape[0]}")

# 12 PR curves
fig,ax=plt.subplots(figsize=(7,6))
for mn in sorted(cls.model.unique()):
    g=cls[cls.model==mn]
    pr,rc,_=precision_recall_curve(g.y_true,g.y_prob)
    ap=np.trapz(pr[::-1],rc[::-1]) if len(pr)>1 else np.nan
    ax.plot(rc,pr,label=f'{mn}')
ax.set_xlabel('Recall'); ax.set_ylabel('Precision'); ax.set_title('Precision-recall curves (outer-test OOF)'); ax.legend(fontsize=8)
savefig('12_pr_curves','Out-of-fold precision-recall curves for classification models.',f"eyes={cls[['participant_id','eye']].drop_duplicates().shape[0]}")

# 13 confusion matrices
cls_models=sorted(cls.model.unique())
fig,axes=plt.subplots(2,4,figsize=(14,7))
axes=axes.reshape(-1)
for i,mn in enumerate(cls_models):
    g=cls[cls.model==mn]
    cm=confusion_matrix(g.y_true,g.y_pred,labels=[0,1])
    sns.heatmap(cm,annot=True,fmt='d',cmap='Blues',ax=axes[i],cbar=False,xticklabels=['Normal','Myopia'],yticklabels=['Normal','Myopia'])
    axes[i].set_title(mn); axes[i].set_xlabel('Pred'); axes[i].set_ylabel('True')
for j in range(i+1,len(axes)): axes[j].axis('off')
fig.suptitle('Confusion matrices (outer-test OOF, -0.50 D cutoff)')
savefig('13_confusion_matrices','Out-of-fold confusion matrices by classification model.',f"eyes={cls[['participant_id','eye']].drop_duplicates().shape[0]}")

# 14 calibration curves
fig,ax=plt.subplots(figsize=(7,6))
for mn in sorted(cls.model.unique()):
    g=cls[cls.model==mn]
    try:
        prob_true, prob_pred = calibration_curve(g.y_true, g.y_prob, n_bins=10, strategy='quantile')
        ax.plot(prob_pred, prob_true, marker='o', linewidth=1, label=mn)
    except Exception:
        pass
ax.plot([0,1],[0,1],'k--',linewidth=1); ax.set_xlabel('Mean predicted probability'); ax.set_ylabel('Fraction positive'); ax.set_title('Calibration curves (outer-test OOF)'); ax.legend(fontsize=8)
savefig('14_calibration_curves','Calibration curves for classification models.',f"eyes={cls[['participant_id','eye']].drop_duplicates().shape[0]}")

# 15 UV1 vs UV2 comparison
fig,axes=plt.subplots(1,2,figsize=(10,4))
for ax,task,title in [(axes[0],'reg','Regression MAE (lower better)'),(axes[1],'cls','Classification Accuracy (higher better)')]:
    t=agg[agg.task==task]
    uv=t[t.model.isin(['UV1','UV2'])].set_index('model')
    metric='MAE_mean' if task=='reg' else 'Accuracy_mean'
    err='MAE_std' if task=='reg' else 'Accuracy_std'
    vals=[uv.loc['UV1',metric],uv.loc['UV2',metric]]
    errs=[uv.loc['UV1',err],uv.loc['UV2',err]]
    ax.bar(['UV1','UV2'],vals,yerr=errs,capsize=4,color=['#4C72B0','#55A868'])
    ax.set_title(title); ax.set_ylabel(metric.replace('_mean',''))
savefig('15_uv1_vs_uv2_comparison','UV1 vs UV2 comparison on key regression/classification metrics.',"folds=5, paired participant-level tests in statistical_comparison.xlsx")

# 16 fold-wise performance
fig,axes=plt.subplots(1,2,figsize=(12,4))
for ax,task,metric in [(axes[0],'reg','MAE'),(axes[1],'cls','Accuracy')]:
    t=fold_df[(fold_df.task==task)&(fold_df.outer_fold.astype(str)!='pooled_outer_test')].copy()
    for mn in sorted(t.model.unique()):
        g=t[t.model==mn].sort_values('outer_fold')
        ax.plot(g.outer_fold.astype(int), g[metric], marker='o', label=mn)
    ax.set_xlabel('Outer fold'); ax.set_ylabel(metric); ax.set_title(f'Fold-wise {metric} ({task})'); ax.legend(fontsize=7,ncol=2)
savefig('16_foldwise_performance','Fold-wise performance by model for regression MAE and classification Accuracy.',"folds=5")

# 17 feature importance (supported models)
# use pooled outer-test trained? no retraining; instead use fold1 saved sklearn models if present for illustration? must not be misleading; better compute permutation-like from saved model not available. Skip if unsupported.
# We'll derive from fold artifacts metadata where available: use RandomForest/XGBoost feature_importances_ averaged over saved fold models.
imp_rows=[]
for task in ['reg','cls']:
    for model in ['Random_Forest','XGBoost']:
        imps=[]
        for fold in range(1,6):
            p=OUT/'models'/f'fold{fold}'/task/f'{model}.joblib'
            if not p.exists(): continue
            try:
                obj=pd.read_pickle(p) if False else None
            except Exception:
                obj=None
            try:
                import joblib
                obj=joblib.load(p)
                est=obj.get('wrapper',{}).get('estimator')
                if est is None: continue
                fi=getattr(est,'feature_importances_',None)
                if fi is not None and len(fi)==len(FEATURE_COLS): imps.append(np.asarray(fi,float))
            except Exception:
                pass
        if imps:
            mean=np.mean(imps,axis=0)
            for f,v in zip(FEATURE_COLS,mean): imp_rows.append({'task':task,'model':model,'feature':f,'importance':float(v)})
if imp_rows:
    imp_df=pd.DataFrame(imp_rows)
    for task in ['reg','cls']:
        sub=imp_df[imp_df.task==task]
        if sub.empty: continue
        fig,ax=plt.subplots(figsize=(8,5))
        pivot=sub.pivot(index='feature',columns='model',values='importance').fillna(0)
        pivot=pivot.loc[pivot.mean(axis=1).sort_values(ascending=True).index]
        pivot.plot(kind='barh',ax=ax)
        ax.set_title(f'Feature importance ({task}, mean over saved outer-fold RF/XGB)'); ax.set_xlabel('Importance')
        savefig(f'17_feature_importance_{task}','Mean feature importance over outer folds for supported tree models; based on saved fold artifacts only.',f"models={sorted(sub.model.unique())}, folds=saved")
else:
    # create placeholder note figure? better skip but include index note
    pass

# 18 bootstrap CI plots
fig,axes=plt.subplots(1,2,figsize=(12,5))
for ax,task,metric in [(axes[0],'reg','MAE'),(axes[1],'cls','Accuracy')]:
    b=boot[(boot.task==task)&(boot.metric==metric)].copy()
    b=b.sort_values('mean', ascending=(task=='reg'))
    ax.errorbar(b['mean'], b['model'], xerr=[b['mean']-b['ci95_lo'], b['ci95_hi']-b['mean']], fmt='o', capsize=3)
    ax.set_xlabel(f'{metric} (participant bootstrap 95% CI)'); ax.set_title(f'{task} {metric} bootstrap CI')
savefig('18_bootstrap_ci_plots','Participant-level bootstrap 95% confidence intervals for key metrics.',"bootstrap=2000, participant-level")

pd.DataFrame(index).to_csv(OUT/'reports'/'figure_index.csv', index=False)
(OUT/'reports'/'figure_index.json').write_text(json.dumps(index,indent=2),encoding='utf-8')
print(json.dumps({'n_figures':len(index),'figures':[i['figure'] for i in index]}))
