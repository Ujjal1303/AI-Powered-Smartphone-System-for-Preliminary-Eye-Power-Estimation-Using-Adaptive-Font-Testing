import warnings, json
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
ROOT=Path.cwd(); P3=ROOT/'results/phase3_full_run1'; P4=ROOT/'results/phase4_audit'
pred=pd.read_csv(P3/'predictions/outer_test_predictions_all.csv')
# compare recalculated vs existing phase3 tables
reg_re=pd.read_csv(P4/'recalculated_metrics'/'regression_summary.csv')
cls_re=pd.read_csv(P4/'recalculated_metrics'/'classification_summary.csv')
reg_old=pd.read_csv(P3/'tables'/'metrics_fold_mean_std.csv')
reg_old=reg_old[reg_old.task=='reg']
cls_old=pd.read_csv(P3/'tables'/'metrics_fold_mean_std.csv')
cls_old=cls_old[cls_old.task=='cls']

def cmp_frames(re_df, old_df, task, metrics):
    rows=[]
    for _,r in re_df.iterrows():
        m=r['model']
        o=old_df[old_df.model==m]
        if o.empty: 
            rows.append({'task':task,'model':m,'metric':'ALL','status':'MISSING_IN_OLD'})
            continue
        o=o.iloc[0]
        for met in metrics:
            rv=r.get(f'{met}_fold_mean',np.nan)
            ov=o.get(f'{met}_mean',np.nan)
            if pd.isna(rv) and pd.isna(ov): continue
            diff=abs(float(rv)-float(ov)) if pd.notna(rv) and pd.notna(ov) else np.nan
            rows.append({'task':task,'model':m,'metric':met,'recalc':rv,'phase3':ov,'abs_diff':diff,'match':bool(diff<=1e-6) if diff==diff else False})
    return pd.DataFrame(rows)

reg_cmp=cmp_frames(reg_re,reg_old,'reg',['MAE','RMSE','R2','MedianAE','within_0.25D','within_0.50D'])
cls_cmp=cmp_frames(cls_re,cls_old,'cls',['Accuracy','Precision','Recall','Sensitivity','Specificity','F1','ROC_AUC','PR_AUC','Brier'])
cmp=pd.concat([reg_cmp,cls_cmp],ignore_index=True)
cmp.to_csv(P4/'table_audit'/'metric_reconciliation.csv',index=False)
cmp.to_excel(P4/'table_audit'/'table_reconciliation.xlsx',index=False)
print(cmp[~cmp['match']].to_string(index=False))
print('MISMATCHES', int((~cmp['match']).sum()), 'TOTAL', len(cmp))
