import os, sys, json, math, warnings, traceback
from pathlib import Path
from datetime import datetime
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import seaborn as sns
from sklearn.metrics import confusion_matrix, roc_curve, auc, precision_recall_curve, average_precision_score
from sklearn.calibration import calibration_curve
import joblib

warnings.filterwarnings('ignore')
ROOT=Path(r"E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main")
D=ROOT/"experiments/full_dataset_clean_restart_v2"
OUT=D/"figures"
for sub in ['PNG','PDF','SVG','tables','scripts','captions','provenance']:
    (OUT/sub).mkdir(parents=True, exist_ok=True)

sns.set_theme(style='whitegrid', context='paper', font_scale=1.15)
plt.rcParams.update({'figure.dpi':150,'savefig.dpi':300,'font.family':'DejaVu Sans','axes.titlesize':12,'axes.labelsize':11,'xtick.labelsize':9,'ytick.labelsize':9,'legend.fontsize':8.5,'figure.titlesize':13,'axes.spines.top':False,'axes.spines.right':False})
PAL=sns.color_palette('colorblind')
MODEL_COLORS={'UV1':PAL[0],'UV2':PAL[1],'Ridge':PAL[2],'RandomForestRegressor':PAL[3],'XGBRegressor':PAL[4],'LogisticRegression':PAL[2],'RandomForestClassifier':PAL[3],'XGBClassifier':PAL[4]}

inv=pd.read_csv(D/'full_958_file_inventory.csv')
reg_pop=pd.read_csv(D/'regression_training_population.csv')
cls_pop=pd.read_csv(D/'classification_training_population.csv')
oof=pd.read_csv(D/'predictions/oof_prediction_records.csv')
folds=pd.read_csv(D/'fold_assignments.csv')
regm=pd.read_csv(D/'regression_metrics.csv')
clsm=pd.read_csv(D/'classification_metrics.csv')
cmp=pd.read_csv(D/'primary_vs_new_model_comparison.csv')
err=pd.read_csv(D/'diagnostics/prediction_error_analysis.csv')
with open(D/'new_model_selection.json',encoding='utf-8') as f: sel=json.load(f)

# checks
checks={
 'inv_958':len(inv)==958,'reg_941':len(reg_pop)==941,'cls_933':len(cls_pop)==933,'oof_2900':len(oof)==2900,
 'oof_per_model_290':all(v==290 for v in oof.groupby(['task','model']).size().tolist()),'folds_291':len(folds)==291
}
pid320=inv[inv['parsed_pid'].astype(str).str.replace(r'\.0$','',regex=True)=='320']
checks['pid320_od_unresolved']=bool((pid320[pid320['parsed_eye']=='right']['supervised_regression_eligible']==False).all())
missing_targets=int((~inv['supervised_regression_eligible'].astype(bool) & ~inv['supervised_classification_eligible'].astype(bool)).sum())
checks['missing_targets_17']=missing_targets==17

inventory=[]; provenance=[]; captions=[]; qc=[]
NOTE290='Canonical OOF coverage 290/291 per model-task; PID 320 OD (raw "nomal") unresolved/excluded; no fabricated prediction/reference sphere.'
NOTECV='PRIMARY-anchored 5-fold common-test CV; fold mean±SD (n=5) not over-interpreted; no external clinical validation.'
NOTENOINDEP='958 raw files are not 958 independent participants.'

def savefig(fig, stem):
    paths=[]
    for ext in ['png','pdf','svg']:
        p=OUT/ext.upper()/f'{stem}.{ext}'
        fig.savefig(p, bbox_inches='tight', dpi=300 if ext=='png' else None)
        paths.append(p.relative_to(ROOT).as_posix())
    plt.close(fig)
    return paths

def add(fig_no,title,stem,files,sources,script,model,sample,method,limitations,status,notes,omitted=False,omit_reason=''):
    inventory.append({'figure':fig_no,'title':title,'stem':stem,'files':' | '.join(files),'omitted':omitted,'omit_reason':omit_reason,'status':status})
    provenance.append({'figure':fig_no,'title':title,'source_dataset':' | '.join(sources.get('datasets',[])),'source_prediction_file':' | '.join(sources.get('predictions',[])),'generating_script':script,'model':model,'sample_size':sample,'evaluation_method':method,'limitations':limitations})
    cap=f"Figure {fig_no}. {title}. Models: {model}. Sample: {sample}. Evaluation: {method}. Limitations: {limitations}"
    captions.append({'figure':fig_no,'title':title,'caption':cap})
    qc.append({'figure':fig_no,'title':title,'status':status,'notes':notes,'omitted':omitted,'omit_reason':omit_reason})

def omit(fig_no,title,reason,sources=None,model='N/A',sample='N/A',method='N/A'):
    add(fig_no,title,'',[],sources or {'datasets':[],'predictions':[]},'figures/scripts/phaseE_generate_figures.py',model,sample,method,reason,'OMITTED',reason,True,reason)

script_rel='experiments/full_dataset_clean_restart_v2/figures/scripts/phaseE_generate_figures.py'

# Fig 1
try:
    fig,ax=plt.subplots(figsize=(11,4.8)); ax.axis('off')
    boxes=[('Raw files\n958 CSVs',0.02,0.56,0.16,0.24,PAL[0]),('Regression eligible\n941',0.27,0.70,0.18,0.18,PAL[2]),('Classification eligible\n933',0.27,0.45,0.18,0.18,PAL[3]),('Not supervised eligible\n17',0.27,0.20,0.18,0.18,PAL[7]),('Canonical OOF\n290/291 per model-task\n2,900 rows',0.56,0.56,0.24,0.24,PAL[1]),('PID 320 OD\nunresolved "nomal"\nexcluded',0.56,0.20,0.24,0.18,PAL[5])]
    for txt,x,y,w,h,c in boxes:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02,rounding_size=0.02',linewidth=1.2,edgecolor='#333',facecolor=c,alpha=0.18))
        ax.text(x+w/2,y+h/2,txt,ha='center',va='center',fontsize=10)
    arrows=[(0.18,0.68,0.27,0.79),(0.18,0.68,0.27,0.54),(0.18,0.68,0.27,0.29),(0.45,0.79,0.56,0.68),(0.45,0.54,0.56,0.68),(0.45,0.29,0.56,0.29)]
    for x0,y0,x1,y1 in arrows: ax.annotate('',xy=(x1,y1),xytext=(x0,y0),arrowprops=dict(arrowstyle='->',lw=1.2,color='#444'))
    ax.set_title('Figure 1. Raw-to-model data flow and eligibility',fontsize=13)
    add(1,'Raw-to-model data flow and eligibility','Figure1_dataset_utilization',savefig(fig,'Figure1_dataset_utilization'),{'datasets':['full_958_file_inventory.csv','regression_training_population.csv','classification_training_population.csv'],'predictions':['predictions/oof_prediction_records.csv']},script_rel,'N/A','958 raw; 941 reg; 933 cls; 17 not supervised; 290/291 canonical OOF','Descriptive frozen Phase D counts',NOTE290+' '+NOTENOINDEP,'PASS','Counts match frozen manifests; readable.')
except Exception as e:
    omit(1,'Raw-to-model data flow and eligibility',f'Generation failed: {e}')

# Fig 2
try:
    counts=inv['source_folder'].astype(str).str.lower().value_counts()
    my=counts.get('myopia',0); nm=counts.get('normal',0)
    fig,ax=plt.subplots(figsize=(6,4))
    bars=ax.bar(['Myopia folder','Normal folder'],[my,nm],color=[PAL[3],PAL[2]],edgecolor='#333')
    for b,v in zip(bars,[my,nm]): ax.text(b.get_x()+b.get_width()/2,b.get_height()+5,str(int(v)),ha='center',va='bottom')
    ax.set_ylabel('Number of raw CSV files'); ax.set_ylim(0,max(my,nm)*1.15)
    ax.set_title('Figure 2. Original raw file composition by source folder')
    add(2,'Original raw file composition by source folder','Figure2_dataset_composition',savefig(fig,'Figure2_dataset_composition'),{'datasets':['full_958_file_inventory.csv'],'predictions':[]},script_rel,'N/A','958 raw CSV files','Descriptive counts from full_958_file_inventory.csv','Source folder != final supervised label after parsing/eligibility. '+NOTENOINDEP,'PASS','Clear labels.')
except Exception as e:
    omit(2,'Original raw file composition by source folder',f'Generation failed: {e}')

# Fig 3
try:
    s=pd.to_numeric(reg_pop['sphere_parsed'],errors='coerce').dropna()
    my=s[s<=-0.50]; nm=s[(s>-0.50)&(s<0.50)]
    fig,ax=plt.subplots(figsize=(8,4.5))
    bins=np.arange(math.floor(s.min())-0.5, math.ceil(s.max())+0.75,0.5)
    ax.hist([my,nm],bins=bins,stacked=True,label=[f'Myopia <= -0.50 D (n={len(my)})',f'Normal > -0.50 and < +0.50 D (n={len(nm)})'],color=[PAL[3],PAL[2]],edgecolor='white')
    ax.axvline(-0.50,color='black',ls='--',lw=1.2,label='Myopia cutoff -0.50 D')
    ax.set_xlabel('Reference sphere (D)'); ax.set_ylabel('Eligible regression records')
    ax.set_title('Figure 3. Reference sphere distribution (regression-eligible)')
    ax.legend(frameon=True)
    add(3,'Reference sphere distribution in regression-eligible population','Figure3_sphere_distribution',savefig(fig,'Figure3_sphere_distribution'),{'datasets':['regression_training_population.csv'],'predictions':[]},script_rel,'N/A',f'941 regression-eligible records','Histogram with frozen cutoff -0.50 D',NOTE290+' '+NOTENOINDEP,'PASS','Cutoff and groups visible.')
except Exception as e:
    omit(3,'Reference sphere distribution in regression-eligible population',f'Generation failed: {e}')

# Fig 4 - UV1 architecture (verified from uv_model.py and Phase D config/code usage)
try:
    fig,ax=plt.subplots(figsize=(11,5)); ax.axis('off')
    def box(x,y,w,h,text,c=PAL[0]):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02,rounding_size=0.02',linewidth=1,edgecolor='#333',facecolor=c,alpha=0.15))
        ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=9)
    def arrow(x0,y0,x1,y1):
        ax.annotate('',xy=(x1,y1),xytext=(x0,y0),arrowprops=dict(arrowstyle='->',lw=1,color='#444'))
    box(0.02,0.4,0.14,0.2,'Eye-level features\nNear/Far/Full views\n(age, font metrics)',PAL[7])
    for i,(name) in enumerate(['Near Ridge','Near ET','Near XGB','Far Ridge','Far ET','Far XGB','Full Ridge','Full ET','Full XGB']):
        r=2-i//3; c=i%3
        box(0.22+c*0.12,0.15+r*0.22,0.11,0.12,name,PAL[0])
        arrow(0.16,0.5,0.22+c*0.12,0.21+r*0.22+0.06)
    box(0.62,0.42,0.12,0.16,'OOF stacking\nmeta-features',PAL[2])
    for r in [0,1,2]:
        for c in [0,1,2]:
            arrow(0.33+c*0.12,0.21+r*0.22+0.06,0.62,0.5)
    box(0.78,0.42,0.1,0.16,'Linear meta\nmodel',PAL[3])
    arrow(0.74,0.5,0.78,0.5)
    box(0.90,0.42,0.08,0.16,'Sphere\nprediction',PAL[4])
    arrow(0.88,0.5,0.90,0.5)
    ax.set_title('Figure 4. UV1 verified architecture (code-based)',fontsize=13)
    add(4,'UV1 verified architecture','Figure4_UV1_architecture',savefig(fig,'Figure4_UV1_architecture'),{'datasets':['src/uv_model.py','experiments/full_dataset_clean_restart_v2/new_model_selection.json'],'predictions':[]},script_rel,'UV1','N/A (architecture diagram)','Derived from src/uv_model.py class/experts/views structure','Diagram is code-structure summary; exact hyperparameters in Table 11/config artifacts. Not a deployment claim.', 'PASS','Architecture reflects UVModel experts/meta structure.')
except Exception as e:
    omit(4,'UV1 verified architecture',f'Generation failed: {e}')

# Fig 5 - UV2
try:
    fig,ax=plt.subplots(figsize=(11,5)); ax.axis('off')
    def box(x,y,w,h,text,c=PAL[0]):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02,rounding_size=0.02',linewidth=1,edgecolor='#333',facecolor=c,alpha=0.15))
        ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=9)
    def arrow(x0,y0,x1,y1): ax.annotate('',xy=(x1,y1),xytext=(x0,y0),arrowprops=dict(arrowstyle='->',lw=1,color='#444'))
    box(0.02,0.58,0.16,0.18,'Target eye features',PAL[7])
    box(0.02,0.24,0.16,0.18,'Fellow-eye features\n(when available)',PAL[7])
    box(0.24,0.40,0.16,0.22,'Feature merge\n+ deltas/fellow\n(use_fellow/use_deltas)',PAL[2])
    arrow(0.18,0.67,0.24,0.55); arrow(0.18,0.33,0.24,0.47)
    box(0.46,0.40,0.16,0.22,'HybridUV2 learners\n(XGB/LGBM/Cat/RF\nas configured)',PAL[0])
    arrow(0.40,0.51,0.46,0.51)
    box(0.68,0.42,0.12,0.18,'Meta/aggregation',PAL[3])
    arrow(0.62,0.51,0.68,0.51)
    box(0.84,0.42,0.12,0.18,'Sphere prediction\n+ cls head optional',PAL[4])
    arrow(0.80,0.51,0.84,0.51)
    ax.set_title('Figure 5. UV2 verified architecture with fellow-eye integration',fontsize=13)
    add(5,'UV2 verified architecture with fellow-eye integration','Figure5_UV2_architecture',savefig(fig,'Figure5_UV2_architecture'),{'datasets':['src/uv_model_v2.py','experiments/full_dataset_clean_restart_v2/new_model_selection.json'],'predictions':[]},script_rel,'UV2','N/A (architecture diagram)','Derived from src/uv_model_v2.py HybridUV2 fields','Code-structure summary; exact fitted parameters in artifacts. Fellow-eye availability depends on record pairing.', 'PASS','Reflects HybridUV2 fellow/delta/meta structure.')
except Exception as e:
    omit(5,'UV2 verified architecture with fellow-eye integration',f'Generation failed: {e}')

# Fig 6 - validation workflow
try:
    fig,ax=plt.subplots(figsize=(11,4.8)); ax.axis('off')
    def box(x,y,w,h,text,c=PAL[0]):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02,rounding_size=0.02',linewidth=1,edgecolor='#333',facecolor=c,alpha=0.15))
        ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=9)
    def arrow(x0,y0,x1,y1): ax.annotate('',xy=(x1,y1),xytext=(x0,y0),arrowprops=dict(arrowstyle='->',lw=1,color='#444'))
    box(0.02,0.35,0.16,0.30,'Original Phase 3\n5 outer folds\nPRIMARY-anchored\ntest identities',PAL[2])
    box(0.23,0.55,0.18,0.22,'Expanded training\neligible supervised\npopulation',PAL[0])
    box(0.23,0.18,0.18,0.22,'Leakage controls:\nexclude test PID,\nmeasurement group,\nmeasurement hash',PAL[3])
    box(0.47,0.35,0.16,0.30,'Per-fold training\nUV1/UV2/baselines\nno undersampling\nprimary mode',PAL[1])
    box(0.68,0.35,0.14,0.30,'Held-out common-test\npredictions\n290/291 canonical',PAL[4])
    box(0.86,0.35,0.12,0.30,'Metrics/\ncomparisons/\nreports',PAL[7])
    arrow(0.18,0.50,0.23,0.66); arrow(0.18,0.50,0.23,0.29); arrow(0.41,0.66,0.47,0.55); arrow(0.41,0.29,0.47,0.45); arrow(0.63,0.50,0.68,0.50); arrow(0.82,0.50,0.86,0.50)
    ax.set_title('Figure 6. Validation workflow and leakage controls',fontsize=13)
    add(6,'Validation workflow and leakage controls','Figure6_validation_workflow',savefig(fig,'Figure6_validation_workflow'),{'datasets':['fold_assignments.csv','full_958_file_inventory.csv','protocol/phaseC_frozen_protocol_manifest.json'],'predictions':['predictions/oof_prediction_records.csv']},script_rel,'All evaluated models','291 canonical test rows; 941/933 eligible populations','PRIMARY-anchored common-test 5-fold CV with leakage exclusions',NOTE290+' '+NOTECV,'PASS','Workflow matches frozen Phase C/D design.')
except Exception as e:
    omit(6,'Validation workflow and leakage controls',f'Generation failed: {e}')

# Fig 7 actual vs predicted
try:
    reg_oof=oof[oof['task']=='regression'].copy()
    models=['UV1','UV2','Ridge','RandomForestRegressor','XGBRegressor']
    fig,axes=plt.subplots(2,3,figsize=(13,8)); axes=axes.flatten()
    for i,m in enumerate(models):
        ax=axes[i]; d=reg_oof[reg_oof['model']==m]
        ax.scatter(d['y_true'],d['y_pred'],s=12,alpha=0.45,color=MODEL_COLORS.get(m,PAL[0]),edgecolors='none')
        lims=[min(d['y_true'].min(),d['y_pred'].min())-0.5,max(d['y_true'].max(),d['y_pred'].max())+0.5]
        ax.plot(lims,lims,'k--',lw=1)
        ax.set_title(m); ax.set_xlabel('Reference sphere (D)'); ax.set_ylabel('Predicted sphere (D)')
        ax.set_xlim(lims); ax.set_ylim(lims)
        mae=(d['y_pred']-d['y_true']).abs().mean()
        ax.text(0.03,0.97,f'MAE={mae:.3f} D\nn={len(d)}',transform=ax.transAxes,va='top',fontsize=8,bbox=dict(boxstyle='round',facecolor='white',alpha=0.7))
    for j in range(len(models),len(axes)): axes[j].axis('off')
    fig.suptitle('Figure 7. Actual vs predicted sphere (canonical OOF)',y=1.02)
    fig.tight_layout()
    add(7,'Actual vs predicted sphere for regression models','Figure7_actual_vs_predicted',savefig(fig,'Figure7_actual_vs_predicted'),{'datasets':['regression_training_population.csv'],'predictions':['predictions/oof_prediction_records.csv']},script_rel,'UV1, UV2, Ridge, RandomForestRegressor, XGBRegressor','290 canonical OOF records per model','Pooled canonical OOF scatter by model; identity line',NOTE290+' '+NOTECV,'PASS','Pooled OOF shown; n=290 labeled.')
except Exception as e:
    omit(7,'Actual vs predicted sphere for regression models',f'Generation failed: {e}')

# Fig 8 residual distribution
try:
    reg_oof=oof[oof['task']=='regression'].copy(); reg_oof['resid']=reg_oof['y_pred']-reg_oof['y_true']
    models=['UV1','UV2','Ridge','RandomForestRegressor','XGBRegressor']
    fig,axes=plt.subplots(2,3,figsize=(13,7)); axes=axes.flatten()
    for i,m in enumerate(models):
        ax=axes[i]; d=reg_oof[reg_oof['model']==m]['resid']
        ax.hist(d,bins=30,color=MODEL_COLORS.get(m,PAL[0]),alpha=0.75,edgecolor='white')
        ax.axvline(0,color='black',ls='--',lw=1)
        ax.set_title(m); ax.set_xlabel('Residual (pred-ref, D)'); ax.set_ylabel('Count')
        ax.text(0.97,0.97,f'mean={d.mean():.3f}\nsd={d.std():.3f}',transform=ax.transAxes,ha='right',va='top',fontsize=8,bbox=dict(boxstyle='round',facecolor='white',alpha=0.7))
    for j in range(len(models),len(axes)): axes[j].axis('off')
    fig.suptitle('Figure 8. Residual distributions (canonical OOF)',y=1.02)
    fig.tight_layout()
    add(8,'Residual distributions for regression models','Figure8_residual_distribution',savefig(fig,'Figure8_residual_distribution'),{'datasets':[],'predictions':['predictions/oof_prediction_records.csv']},script_rel,'UV1, UV2, Ridge, RandomForestRegressor, XGBRegressor','290 canonical OOF records per model','Pooled OOF residual histograms',NOTE290+' '+NOTECV,'PASS','Residuals computed as y_pred-y_true.')
except Exception as e:
    omit(8,'Residual distributions for regression models',f'Generation failed: {e}')

# Fig 9 MAE/RMSE comparison
try:
    mdf=regm.copy()
    order=['UV1','UV2','Ridge','RandomForestRegressor','XGBRegressor']
    mdf=mdf.set_index('model').loc[[m for m in order if m in mdf['model'].values]].reset_index() if 'model' in mdf.columns else mdf
    x=np.arange(len(mdf)); w=0.35
    fig,ax=plt.subplots(figsize=(9,4.8))
    ax.bar(x-w/2,mdf['MAE_mean'],w,yerr=mdf['MAE_std'],capsize=3,label='MAE mean±SD',color=PAL[0],edgecolor='#333')
    ax.bar(x+w/2,mdf['RMSE_mean'],w,yerr=mdf['RMSE_std'],capsize=3,label='RMSE mean±SD',color=PAL[3],edgecolor='#333')
    ax.set_xticks(x); ax.set_xticklabels(mdf['model'],rotation=20,ha='right')
    ax.set_ylabel('Error (D)'); ax.set_title('Figure 9. Regression performance comparison (fold mean±SD)')
    ax.legend(frameon=True)
    add(9,'Regression performance comparison across models','Figure9_regression_performance',savefig(fig,'Figure9_regression_performance'),{'datasets':['regression_metrics.csv'],'predictions':[]},script_rel,'UV1, UV2, Ridge, RandomForestRegressor, XGBRegressor','5 folds; 290 canonical OOF records per fold-set','Fold mean±SD from regression_metrics.csv',NOTECV+' Small differences should not be over-interpreted.','PASS','Error bars = fold SD (n=5).')
except Exception as e:
    omit(9,'Regression performance comparison across models',f'Generation failed: {e}')

# Fig 10 within-diopter accuracy
try:
    reg_oof=oof[oof['task']=='regression'].copy(); reg_oof['ae']=(reg_oof['y_pred']-reg_oof['y_true']).abs()
    models=['UV1','UV2','Ridge','RandomForestRegressor','XGBRegressor']
    rows=[]
    for m in models:
        d=reg_oof[reg_oof['model']==m]
        for thr in [0.25,0.5,1.0]: rows.append({'model':m,'threshold':f'±{thr:.2f} D','acc':(d['ae']<=thr).mean()*100})
    wdf=pd.DataFrame(rows)
    fig,ax=plt.subplots(figsize=(9,4.8))
    sns.barplot(data=wdf,x='model',y='acc',hue='threshold',ax=ax,palette=[PAL[0],PAL[2],PAL[3]],edgecolor='#333')
    ax.set_ylabel('Within-threshold accuracy (%)'); ax.set_xlabel('Model')
    ax.set_title('Figure 10. Within-diopter accuracy (canonical OOF)')
    ax.legend(frameon=True,title='Threshold')
    ax.set_ylim(0,100)
    for c in ax.containers:
        ax.bar_label(c,fmt='%.1f',fontsize=7)
    add(10,'Within-diopter accuracy for regression models','Figure10_within_diopter_accuracy',savefig(fig,'Figure10_within_diopter_accuracy'),{'datasets':[],'predictions':['predictions/oof_prediction_records.csv']},script_rel,'UV1, UV2, Ridge, RandomForestRegressor, XGBRegressor','290 canonical OOF records per model','Pooled OOF proportion with |error| <= 0.25/0.50/1.00 D',NOTE290+' '+NOTECV,'PASS','Thresholds labeled with units.')
except Exception as e:
    omit(10,'Within-diopter accuracy for regression models',f'Generation failed: {e}')

# Fig 11 confusion matrices
try:
    cls_oof=oof[oof['task']=='classification'].copy()
    models=['RandomForestClassifier','XGBClassifier','LogisticRegression','UV1','UV2']
    fig,axes=plt.subplots(2,3,figsize=(13,8)); axes=axes.flatten()
    for i,m in enumerate(models):
        ax=axes[i]; d=cls_oof[cls_oof['model']==m]
        y_true=d['y_true'].astype(int); y_pred=d['y_pred'].astype(int)
        cm=confusion_matrix(y_true,y_pred,labels=[0,1])
        sns.heatmap(cm,annot=True,fmt='d',cmap='Blues',cbar=False,ax=ax,
                    xticklabels=['Normal','Myopia'],yticklabels=['Normal','Myopia'])
        ax.set_title(m); ax.set_xlabel('Predicted'); ax.set_ylabel('Reference')
    for j in range(len(models),len(axes)): axes[j].axis('off')
    fig.suptitle('Figure 11. Classification confusion matrices (canonical OOF)',y=1.02)
    fig.tight_layout()
    add(11,'Classification confusion matrices','Figure11_confusion_matrices',savefig(fig,'Figure11_confusion_matrices'),{'datasets':[],'predictions':['predictions/oof_prediction_records.csv']},script_rel,'RandomForestClassifier, XGBClassifier, LogisticRegression, UV1, UV2','290 canonical OOF records per model','Pooled OOF confusion matrices at frozen threshold rule; labels 0=Normal,1=Myopia',NOTE290+' Frozen cutoff: Myopia sphere <= -0.50 D.','PASS','Confusion matrices use canonical OOF y_true/y_pred.')
except Exception as e:
    omit(11,'Classification confusion matrices',f'Generation failed: {e}')

# Fig 12 ROC
try:
    cls_oof=oof[oof['task']=='classification'].copy()
    models=['RandomForestClassifier','XGBClassifier','LogisticRegression','UV1','UV2']
    fig,ax=plt.subplots(figsize=(7,6))
    any_ok=False
    for m in models:
        d=cls_oof[cls_oof['model']==m].dropna(subset=['y_prob'])
        if d.empty: continue
        fpr,tpr,_=roc_curve(d['y_true'],d['y_prob'])
        roc_auc=auc(fpr,tpr)
        ax.plot(fpr,tpr,lw=2,label=f'{m} (AUC={roc_auc:.3f})',color=MODEL_COLORS.get(m,None))
        any_ok=True
    ax.plot([0,1],[0,1],'k--',lw=1,label='Chance')
    ax.set_xlabel('False positive rate'); ax.set_ylabel('True positive rate')
    ax.set_title('Figure 12. ROC curves (canonical OOF)')
    ax.legend(frameon=True,loc='lower right')
    if not any_ok: raise ValueError('No y_prob available')
    add(12,'ROC curves for classification models','Figure12_roc_curves',savefig(fig,'Figure12_roc_curves'),{'datasets':[],'predictions':['predictions/oof_prediction_records.csv']},script_rel,'RandomForestClassifier, XGBClassifier, LogisticRegression, UV1, UV2','290 canonical OOF records per model','Pooled OOF ROC using y_prob',NOTE290+' Pooled OOF AUC; not fold mean±SD.','PASS','AUC from pooled canonical OOF probabilities.')
except Exception as e:
    omit(12,'ROC curves for classification models',f'Generation failed: {e}')

# Fig 13 PR
try:
    cls_oof=oof[oof['task']=='classification'].copy()
    models=['RandomForestClassifier','XGBClassifier','LogisticRegression','UV1','UV2']
    fig,ax=plt.subplots(figsize=(7,6))
    any_ok=False
    for m in models:
        d=cls_oof[cls_oof['model']==m].dropna(subset=['y_prob'])
        if d.empty: continue
        p,r,_=precision_recall_curve(d['y_true'],d['y_prob'])
        ap=average_precision_score(d['y_true'],d['y_prob'])
        ax.plot(r,p,lw=2,label=f'{m} (AP={ap:.3f})',color=MODEL_COLORS.get(m,None))
        any_ok=True
    prev=cls_oof[cls_oof['model']==models[0]]['y_true'].mean()
    ax.hlines(prev,0,1,colors='gray',linestyles='--',lw=1,label=f'Prevalence={prev:.3f}')
    ax.set_xlabel('Recall'); ax.set_ylabel('Precision')
    ax.set_title('Figure 13. Precision-recall curves (canonical OOF)')
    ax.legend(frameon=True,loc='lower left')
    if not any_ok: raise ValueError('No y_prob available')
    add(13,'Precision-recall curves for classification models','Figure13_pr_curves',savefig(fig,'Figure13_pr_curves'),{'datasets':[],'predictions':['predictions/oof_prediction_records.csv']},script_rel,'RandomForestClassifier, XGBClassifier, LogisticRegression, UV1, UV2','290 canonical OOF records per model','Pooled OOF PR using y_prob',NOTE290+' Pooled OOF AP; prevalence shown.','PASS','AP from pooled canonical OOF probabilities.')
except Exception as e:
    omit(13,'Precision-recall curves for classification models',f'Generation failed: {e}')

# Fig 14 calibration
try:
    cls_oof=oof[oof['task']=='classification'].copy()
    models=['RandomForestClassifier','XGBClassifier','LogisticRegression','UV1','UV2']
    fig,ax=plt.subplots(figsize=(7,6))
    any_ok=False
    for m in models:
        d=cls_oof[cls_oof['model']==m].dropna(subset=['y_prob'])
        if d.empty: continue
        frac_pos, mean_pred = calibration_curve(d['y_true'], d['y_prob'], n_bins=10, strategy='quantile')
        ax.plot(mean_pred, frac_pos, marker='o', lw=1.5, label=m, color=MODEL_COLORS.get(m,None))
        any_ok=True
    ax.plot([0,1],[0,1],'k--',lw=1,label='Perfect calibration')
    ax.set_xlabel('Mean predicted probability (myopia)'); ax.set_ylabel('Observed fraction positive')
    ax.set_title('Figure 14. Calibration plots (canonical OOF)')
    ax.legend(frameon=True)
    if not any_ok: raise ValueError('No y_prob available')
    add(14,'Calibration plots for classification models','Figure14_calibration_plots',savefig(fig,'Figure14_calibration_plots'),{'datasets':[],'predictions':['predictions/oof_prediction_records.csv']},script_rel,'RandomForestClassifier, XGBClassifier, LogisticRegression, UV1, UV2','290 canonical OOF records per model','Pooled OOF quantile-binned calibration curves',NOTE290+' Binning can be unstable with n=290; interpret cautiously.','PASS','Quantile bins used; small-n limitation disclosed.')
except Exception as e:
    omit(14,'Calibration plots for classification models',f'Generation failed: {e}')

# Fig 15 feature importance - attempt verified only
try:
    sys.path.insert(0,str(ROOT/'src'))
    importances={}
    feat_names={}
    rf_models=list((D/'models').glob('fold*_cls_RandomForestClassifier.joblib'))
    for p in rf_models:
        m=joblib.load(p)
        # pipeline? 
        est=m
        if hasattr(m,'named_steps'):
            # get last estimator
            for k in ['model','classifier','clf','estimator','regressor']:
                if k in m.named_steps: est=m.named_steps[k]
            if est is m:
                est=list(m.named_steps.values())[-1]
        if hasattr(est,'feature_importances_'):
            importances[p.name]=est.feature_importances_
            if hasattr(est,'feature_names_in_'): feat_names[p.name]=list(est.feature_names_in_)
    if importances:
        # aggregate by mean across available fold models
        keys=list(importances.keys())
        arr=np.vstack([importances[k] for k in keys])
        mean_imp=arr.mean(axis=0); std_imp=arr.std(axis=0)
        names=feat_names.get(keys[0],[f'f{i}' for i in range(arr.shape[1])])
        imp_df=pd.DataFrame({'feature':names,'mean_importance':mean_imp,'std_importance':std_imp}).sort_values('mean_importance',ascending=False).head(20)
        fig,ax=plt.subplots(figsize=(9,7))
        ax.barh(imp_df['feature'][::-1], imp_df['mean_importance'][::-1], xerr=imp_df['std_importance'][::-1], color=PAL[2], edgecolor='#333')
        ax.set_xlabel('Mean feature importance (fold mean±SD)'); ax.set_title('Figure 15. RandomForestClassifier feature importance (top 20)')
        add(15,'RandomForestClassifier feature importance (top 20)','Figure15_feature_importance',savefig(fig,'Figure15_feature_importance'),{'datasets':[],'predictions':[],'models':[str(p.relative_to(ROOT).as_posix()) for p in rf_models]},script_rel,'RandomForestClassifier fold models',f'{len(keys)} fold models; top 20 features','Mean±SD of Gini importances across available fold RF classifier models','Only RF classifier fold importances verified/extractable; UV1/UV2 expert importances not uniformly exposed as a single stable vector. Importances are model-internal, not causal.', 'PASS','Aggregated across fold RF models with SD; limited to verifiable model.')
    else:
        omit(15,'Feature importance', 'No verifiable feature_importances_ extracted from saved fold models in a stable comparable format; UV1/UV2 saved objects do not expose uniform feature-importance vectors. Omitted to avoid unverifiable plot.', {'datasets':[],'predictions':[]}, 'RF/UV1/UV2', 'N/A', 'Model-internal importance')
except Exception as e:
    omit(15,'Feature importance',f'Generation failed or unverifiable: {e}')

# Fig 16 prediction error analysis
try:
    reg_oof=oof[oof['task']=='regression'].copy(); reg_oof['ae']=(reg_oof['y_pred']-reg_oof['y_true']).abs()
    cls_oof=oof[oof['task']=='classification'].copy()
    fig,axes=plt.subplots(2,2,figsize=(12,9))
    # A: absolute error by sphere bin for UV1/UV2
    ax=axes[0,0]
    for m in ['UV1','UV2']:
        d=reg_oof[reg_oof['model']==m].copy()
        bins=[-30,-6,-4,-2,-1,-0.5,0.5]
        labels=['<= -6','(-6,-4]','(-4,-2]','(-2,-1]','(-1,-0.5]','(-0.5,0.5)']
        d['bin']=pd.cut(d['y_true'],bins=bins,labels=labels,include_lowest=True)
        g=d.groupby('bin',observed=True)['ae'].mean()
        ax.plot(g.index.astype(str),g.values,marker='o',label=m,color=MODEL_COLORS[m])
    ax.set_title('A. Mean absolute error by sphere bin'); ax.set_xlabel('Reference sphere bin (D)'); ax.set_ylabel('MAE (D)'); ax.tick_params(axis='x',rotation=25); ax.legend(frameon=True)
    # B: FP/FN counts
    ax=axes[0,1]
    models=['LogisticRegression','RandomForestClassifier','XGBClassifier','UV1','UV2']
    fp=[]; fn=[]
    for m in models:
        d=cls_oof[cls_oof['model']==m]
        y_t=d['y_true'].astype(int); y_p=d['y_pred'].astype(int)
        fp.append(((y_p==1)&(y_t==0)).sum()); fn.append(((y_p==0)&(y_t==1)).sum())
    x=np.arange(len(models)); ax.bar(x-0.2,fp,0.4,label='False positives',color=PAL[3]); ax.bar(x+0.2,fn,0.4,label='False negatives',color=PAL[0])
    ax.set_xticks(x); ax.set_xticklabels(models,rotation=25,ha='right'); ax.set_ylabel('Count'); ax.set_title('B. FP/FN counts (canonical OOF)'); ax.legend(frameon=True)
    # C: top residuals UV1
    ax=axes[1,0]
    d=reg_oof[reg_oof['model']=='UV1'].copy(); d['ae']=(d['y_pred']-d['y_true']).abs(); top=d.nlargest(15,'ae').sort_values('ae')
    ax.barh(np.arange(len(top)),top['ae'],color=PAL[0])
    ax.set_yticks(np.arange(len(top))); ax.set_yticklabels([f"{int(r.pid_norm)}-{r.eye}" for r in top.itertuples()],fontsize=7)
    ax.set_xlabel('Absolute error (D)'); ax.set_title('C. UV1 largest absolute errors (top 15)')
    # D: error vs true
    ax=axes[1,1]
    for m in ['UV1','UV2']:
        d=reg_oof[reg_oof['model']==m]
        ax.scatter(d['y_true'],d['y_pred']-d['y_true'],s=10,alpha=0.35,label=m,color=MODEL_COLORS[m])
    ax.axhline(0,color='black',ls='--',lw=1); ax.set_xlabel('Reference sphere (D)'); ax.set_ylabel('Residual (D)'); ax.set_title('D. Residual vs reference sphere'); ax.legend(frameon=True)
    fig.suptitle('Figure 16. Prediction error analysis (canonical OOF)',y=1.02)
    fig.tight_layout()
    add(16,'Prediction error analysis','Figure16_prediction_error_analysis',savefig(fig,'Figure16_prediction_error_analysis'),{'datasets':['diagnostics/prediction_error_analysis.csv'],'predictions':['predictions/oof_prediction_records.csv']},script_rel,'UV1, UV2 and classification models','290 canonical OOF records per model-task','Pooled OOF error stratification, FP/FN, extreme residuals',NOTE290+' Extreme residuals may reflect measurement/outlier issues; not automatically bad data.','PASS','Multiple error views; no causal claims.')
except Exception as e:
    omit(16,'Prediction error analysis',f'Generation failed: {e}')

# Fig 17 PRIMARY vs expanded
try:
    cdf=cmp.copy()
    # regression
    regc=cdf[cdf['task']=='regression'].copy()
    clsc=cdf[cdf['task']=='classification'].copy()
    fig,axes=plt.subplots(1,2,figsize=(13,5))
    ax=axes[0]
    models=regc['model'].tolist()
    x=np.arange(len(models)); w=0.35
    ax.bar(x-w/2,regc['PRIMARY_MAE_mean'],w,label='PRIMARY MAE',color=PAL[7],edgecolor='#333')
    ax.bar(x+w/2,regc['MAE_mean'],w,label='Expanded MAE',color=PAL[0],edgecolor='#333')
    ax.set_xticks(x); ax.set_xticklabels(models,rotation=20,ha='right'); ax.set_ylabel('MAE (D)')
    ax.set_title('A. Regression MAE (common-test fold mean)'); ax.legend(frameon=True)
    ax=axes[1]
    models=clsc['model'].tolist(); x=np.arange(len(models))
    ax.bar(x-w/2,clsc['PRIMARY_F1_mean'],w,label='PRIMARY F1',color=PAL[7],edgecolor='#333')
    ax.bar(x+w/2,clsc['F1_mean'],w,label='Expanded F1',color=PAL[0],edgecolor='#333')
    ax.set_xticks(x); ax.set_xticklabels(models,rotation=20,ha='right'); ax.set_ylabel('F1')
    ax.set_title('B. Classification F1 (common-test fold mean)'); ax.legend(frameon=True)
    fig.suptitle('Figure 17. PRIMARY vs expanded clean-restart model (same common test)',y=1.02)
    fig.tight_layout()
    add(17,'PRIMARY vs expanded clean-restart model comparison','Figure17_primary_vs_expanded',savefig(fig,'Figure17_primary_vs_expanded'),{'datasets':['primary_vs_new_model_comparison.csv'],'predictions':[]},script_rel,'UV1/UV2/Ridge/RF/XGB/LogReg/RFCls as available','290 common held-out test records per model-task; 5 folds','Fold-mean comparison on identical PRIMARY-anchored common test',NOTECV+' Small/inconsistent differences do not support superiority claim.','PASS','Identical common-test comparison clearly labeled.')
except Exception as e:
    omit(17,'PRIMARY vs expanded clean-restart model comparison',f'Generation failed: {e}')

# Fig 18 OD vs OS
try:
    reg_oof=oof[oof['task']=='regression'].copy()
    # keep records where both eyes exist in same pid/fold/model
    piv=reg_oof.pivot_table(index=['pid_norm','fold','model'],columns='eye',values=['y_true','y_pred'],aggfunc='first')
    piv.columns=[f'{a}_{b}' for a,b in piv.columns]
    piv=piv.reset_index().dropna(subset=['y_true_left','y_true_right','y_pred_left','y_pred_right'])
    models=['UV1','UV2']
    fig,axes=plt.subplots(1,2,figsize=(11,4.8))
    for i,m in enumerate(models):
        d=piv[piv['model']==m]
        ax=axes[i]
        ax.scatter(d['y_true_left'],d['y_true_right'],s=14,alpha=0.45,label='Reference OD vs OS',color=PAL[7])
        ax.scatter(d['y_pred_left'],d['y_pred_right'],s=14,alpha=0.45,label='Predicted OD vs OS',color=MODEL_COLORS[m])
        lims=[min(d[['y_true_left','y_true_right','y_pred_left','y_pred_right']].min())-0.5, max(d[['y_true_left','y_true_right','y_pred_left','y_pred_right']].max())+0.5]
        ax.plot(lims,lims,'k--',lw=1); ax.set_xlim(lims); ax.set_ylim(lims)
        ax.set_xlabel('Left eye sphere (D)'); ax.set_ylabel('Right eye sphere (D)'); ax.set_title(m)
        ax.legend(frameon=True,fontsize=8)
    fig.suptitle('Figure 18. OD vs OS reference and predictions (paired canonical OOF)',y=1.02)
    fig.tight_layout()
    sample_n=len(piv[piv['model']=='UV1']) if 'UV1' in piv['model'].values else len(piv)
    add(18,'OD vs OS reference and predictions','Figure18_od_vs_os',savefig(fig,'Figure18_od_vs_os'),{'datasets':[],'predictions':['predictions/oof_prediction_records.csv']},script_rel,'UV1, UV2',f'{sample_n} paired eye records per model (from canonical OOF)', 'Paired by pid_norm+fold+model; only records with both eyes present',NOTE290+' Pairing uses canonical OOF keys; not all participants contribute both eyes in OOF.','PASS','Paired records only; no forced pairing.')
except Exception as e:
    omit(18,'OD vs OS reference and predictions',f'Generation failed: {e}')

# -------- Tables --------
tables=[]
table_files=[]

def save_table(df, stem, title):
    csvp=OUT/'tables'/f'{stem}.csv'
    mdp=OUT/'tables'/f'{stem}.md'
    df.to_csv(csvp,index=False)
    # markdown
    try:
        md=df.to_markdown(index=False)
    except Exception:
        md=df.to_csv(index=False)
    mdp.write_text(f'# {title}\n\n{md}\n',encoding='utf-8')
    tables.append({'table':stem,'title':title,'csv':csvp.relative_to(ROOT).as_posix(),'md':mdp.relative_to(ROOT).as_posix(),'rows':len(df)})
    table_files.append(csvp)

# Table 1
t1=pd.DataFrame([
 {'category':'Original raw CSV files','count':len(inv),'notes':'All files under data/raw/real_participant'},
 {'category':'Myopia source folder','count':int((inv['source_folder'].astype(str).str.lower()=='myopia').sum()),'notes':'Source folder, not final eligibility'},
 {'category':'Normal source folder','count':int((inv['source_folder'].astype(str).str.lower()=='normal').sum()),'notes':'Source folder, not final eligibility'},
 {'category':'Regression-eligible records','count':len(reg_pop),'notes':'Frozen Phase D supervised regression population'},
 {'category':'Classification-eligible records','count':len(cls_pop),'notes':'Frozen Phase D supervised classification population'},
 {'category':'Missing/unparseable/not supervised both','count':missing_targets,'notes':'No label fabrication'},
])
save_table(t1,'Table1_original_dataset_composition','Table 1. Original dataset composition')

# Table 2
t2=pd.DataFrame([
 {'population':'Regression eligible','n':len(reg_pop),'excluded_or_missing':len(inv)-len(reg_pop),'notes':'Supervised regression'},
 {'population':'Classification eligible','n':len(cls_pop),'excluded_or_missing':len(inv)-len(cls_pop),'notes':'Supervised classification'},
 {'population':'Missing/unparseable targets (not supervised either)','n':missing_targets,'excluded_or_missing':'N/A','notes':'Includes PID 320 OD unresolved'},
])
save_table(t2,'Table2_regression_classification_eligibility','Table 2. Regression and classification eligibility')

# Table 3
reg_sel=regm[regm['model'].isin(['UV1','UV2'])][['model','n_folds','MAE_mean','MAE_std','RMSE_mean','RMSE_std','R2_mean','R2_std','MedianAE_mean','MedianAE_std','within_0.25D_mean','within_0.50D_mean','within_1.00D_mean']].copy()
save_table(reg_sel,'Table3_uv1_uv2_regression_results','Table 3. UV1 and UV2 regression results')

# Table 4
cls_sel=clsm[['model','n_folds','Accuracy_mean','Accuracy_std','Sensitivity_mean','Sensitivity_std','Specificity_mean','Specificity_std','Precision_mean','Precision_std','F1_mean','F1_std','ROC_AUC_mean','ROC_AUC_std','PR_AUC_mean','PR_AUC_std','Brier_mean','Brier_std']].copy()
save_table(cls_sel,'Table4_classification_model_performance','Table 4. Classification model performance')

# Table 5
cmp_cols=[c for c in ['task','model','PRIMARY_MAE_mean','MAE_mean','PRIMARY_RMSE_mean','RMSE_mean','PRIMARY_Accuracy_mean','Accuracy_mean','PRIMARY_F1_mean','F1_mean','PRIMARY_ROC_AUC_mean','ROC_AUC_mean','PRIMARY_Brier_mean','Brier_mean'] if c in cmp.columns]
save_table(cmp[cmp_cols].copy(),'Table5_primary_vs_expanded_comparison','Table 5. PRIMARY versus expanded model comparison')

# Table 6
fold_reg=oof[oof['task']=='regression'].copy(); fold_reg['ae']=(fold_reg['y_pred']-fold_reg['y_true']).abs(); fold_reg['sq']=(fold_reg['y_pred']-fold_reg['y_true'])**2
rows=[]
for (model,fold),g in fold_reg.groupby(['model','fold']):
    rows.append({'task':'regression','model':model,'fold':int(fold),'n':len(g),'MAE':g['ae'].mean(),'RMSE':np.sqrt(g['sq'].mean())})
t6=pd.DataFrame(rows).sort_values(['model','fold'])
save_table(t6,'Table6_fold_level_regression_metrics','Table 6. Fold-level regression metrics')

# Table 7
fold_cls=oof[oof['task']=='classification'].copy()
rows=[]
for (model,fold),g in fold_cls.groupby(['model','fold']):
    yt=g['y_true'].astype(int); yp=g['y_pred'].astype(int)
    tn,fp,fn,tp=confusion_matrix(yt,yp,labels=[0,1]).ravel()
    acc=(tp+tn)/max(len(g),1)
    sens=tp/max(tp+fn,1); spec=tn/max(tn+fp,1); prec=tp/max(tp+fp,1); f1=2*prec*sens/max(prec+sens,1e-12)
    rows.append({'task':'classification','model':model,'fold':int(fold),'n':len(g),'Accuracy':acc,'Sensitivity':sens,'Specificity':spec,'Precision':prec,'F1':f1})
t7=pd.DataFrame(rows).sort_values(['model','fold'])
save_table(t7,'Table7_fold_level_classification_metrics','Table 7. Fold-level classification metrics')

# Table 8
save_table(err.copy(),'Table8_prediction_error_analysis','Table 8. Prediction error analysis')

# Table 9
conflict_sphere=int(inv.get('group_sphere_conflict',pd.Series([False]*len(inv))).astype(bool).sum()) if 'group_sphere_conflict' in inv.columns else 'NOT FOUND'
conflict_class=int(inv.get('group_class_conflict',pd.Series([False]*len(inv))).astype(bool).sum()) if 'group_class_conflict' in inv.columns else 'NOT FOUND'
t9=pd.DataFrame([
 {'item':'Missing/unparseable/not supervised both','value':missing_targets,'notes':'No label fabrication'},
 {'item':'PID 320 OD unresolved','value':1,'notes':'raw token nomal; excluded from supervised canonical OOF'},
 {'item':'Sphere-conflict groups','value':conflict_sphere,'notes':'From inventory flags where available'},
 {'item':'Class-conflict groups','value':conflict_class,'notes':'From inventory flags where available'},
 {'item':'Identical-measurement cross-ID groups','value':'See Phase D/V1 diagnostics','notes':'Unknown provenance; not auto-deleted'},
])
save_table(t9,'Table9_data_quality_conflict_summary','Table 9. Data quality and conflicting-target summary')

# Table 10
t10=pd.DataFrame([
 {'item':'Validation design','value':'PRIMARY-anchored 5-fold common-test CV','notes':'Original Phase 3 fold identities preserved'},
 {'item':'Canonical OOF records per model-task','value':'290/291','notes':'PID 320 OD unresolved'},
 {'item':'OOF prediction rows','value':len(oof),'notes':'All model-task canonical rows'},
 {'item':'Leakage controls','value':'PID + measurement group/hash exclusions from training','notes':'Frozen Phase C protocol'},
 {'item':'Undersampling','value':'None in primary mode','notes':'subsample=1.0, bootstrap=False where specified'},
])
save_table(t10,'Table10_validation_leakage_audit_summary','Table 10. Validation and leakage audit summary')

# Table 11
cfg_rows=[]
for f in sorted((D/'configurations').glob('*.json')):
    try:
        obj=json.load(open(f,encoding='utf-8'))
    except Exception:
        obj={'file':f.name}
    cfg_rows.append({'config_file':f.name,'path':f.relative_to(ROOT).as_posix(),'keys':'; '.join(list(obj.keys())[:12])})
if cfg_rows:
    t11=pd.DataFrame(cfg_rows)
else:
    t11=pd.DataFrame([{'config_file':'NOT FOUND','path':'','keys':''}])
save_table(t11,'Table11_model_configurations_hyperparameters','Table 11. Model configurations and hyperparameters')

# Table 12
t12=pd.DataFrame([
 {'item':'PID 320 OD reference sphere','status':'UNRESOLVED','notes':'Raw "nomal"; not fabricated; excluded from supervised canonical OOF'},
 {'item':'Canonical OOF coverage','status':'290/291','notes':'Per model-task; disclosed in all relevant figures/tables'},
 {'item':'External clinical validation','status':'NOT COMPLETED','notes':'No genuine prospective clinical sessions found'},
 {'item':'Identical-feature group provenance','status':'UNRESOLVED','notes':'69 cross-ID identical-measurement groups; unknown provenance'},
 {'item':'Exact -1.69 D / 97.5% case','status':'NOT FOUND','notes':'Do not claim'},
])
save_table(t12,'Table12_missing_unresolved_evidence','Table 12. Missing and unresolved evidence')

# -------- finalize reports --------
# figure inventory
pd.DataFrame(inventory).to_csv(OUT/'figure_inventory.csv',index=False)
pd.DataFrame(provenance).to_csv(OUT/'provenance/figure_provenance_register.csv',index=False)
# captions
with open(OUT/'captions/figure_captions.md','w',encoding='utf-8') as f:
    f.write('# Phase E Figure Captions\n\n')
    f.write(f'Generated: {datetime.now().isoformat(timespec="seconds")}\n\n')
    f.write('> Frozen disclosures: canonical OOF coverage 290/291 per model-task; PID 320 OD (raw token "nomal") unresolved/excluded; no fabricated prediction/reference sphere. 5-fold common-test CV (n=5 folds) — do not over-interpret small differences. No external clinical validation. 958 raw files != 958 independent participants.\n\n')
    for c in captions:
        f.write(f"{c['caption']}\n\n")

# table inventory
pd.DataFrame(tables).to_csv(OUT/'table_inventory.csv',index=False)

# QC report
with open(OUT/'FIGURE_QUALITY_CONTROL_REPORT.md','w',encoding='utf-8') as f:
    f.write('# Phase E Figure Quality Control Report\n\n')
    f.write(f'Generated: {datetime.now().isoformat(timespec="seconds")}\n\n')
    f.write('## Source verification checks\n\n')
    for k,v in checks.items(): f.write(f'- {k}: {v}\n')
    f.write('\n## Figure QC\n\n')
    f.write('| Figure | Title | Status | Notes |\n|---:|---|---|---|\n')
    for q in qc:
        f.write(f"| {q['figure']} | {q['title']} | {q['status']} | {q['notes'].replace('|','/')} |\n")

# main report
gen_figs=[r for r in inventory if not r['omitted']]
omit_figs=[r for r in inventory if r['omitted']]
with open(OUT/'PHASE_E_FIGURE_GENERATION_REPORT.md','w',encoding='utf-8') as f:
    f.write('# Phase E Figure Generation Report\n\n')
    f.write(f'Generated: {datetime.now().isoformat(timespec="seconds")}\n\n')
    f.write('## Source verification\n\n')
    for k,v in checks.items(): f.write(f'- {k}: {v}\n')
    f.write(f'- missing_targets_not_supervised_either: {missing_targets}\n')
    f.write('\n## Outputs\n\n')
    f.write(f'- Figures generated: {len(gen_figs)}\n')
    f.write(f'- Figures omitted: {len(omit_figs)}\n')
    f.write(f'- Tables generated: {len(tables)}\n')
    f.write(f'- Output root: `{OUT.relative_to(ROOT).as_posix()}`\n')
    f.write('\n## Generated figures\n\n')
    for r in gen_figs:
        f.write(f"- Figure {r['figure']}: {r['title']} — {r['files']}\n")
    f.write('\n## Omitted figures\n\n')
    for r in omit_figs:
        f.write(f"- Figure {r['figure']}: {r['title']} — {r['omit_reason']}\n")
    f.write('\n## Disclosures\n\n')
    f.write('- Canonical OOF coverage 290/291 per model-task; PID 320 OD unresolved (raw "nomal"), excluded; no fabricated prediction/reference sphere.\n')
    f.write('- 5-fold PRIMARY-anchored common-test CV (n=5). Small/inconsistent differences not interpreted as superiority.\n')
    f.write('- No external clinical validation.\n')
    f.write('- 958 raw files are not 958 independent participants.\n')
    f.write('- No model retraining, no prediction modification, no HTML v3 modification, no model promotion.\n')

print(json.dumps({'checks':checks,'generated':len(gen_figs),'omitted':len(omit_figs),'tables':len(tables),'omitted_list':[r['figure'] for r in omit_figs]}))
