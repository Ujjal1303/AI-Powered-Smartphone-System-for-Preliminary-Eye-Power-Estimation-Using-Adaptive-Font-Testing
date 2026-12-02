import json, os, datetime, shutil
from pathlib import Path
import numpy as np, pandas as pd
ROOT=Path.cwd(); P3=ROOT/'results/phase3_full_run1'; P4=ROOT/'results/phase4_audit'
# copy-as-corrected only where we have issues: none of figures need data correction; tables with minor naming/context issues -> corrected versions with clear metadata
# Create corrected tables: regression/classification summaries including pooled+fold mean/std and caveat; paired stats corrected file.
reg=pd.read_csv(P4/'recalculated_metrics'/'regression_summary.csv')
cls=pd.read_csv(P4/'recalculated_metrics'/'classification_summary.csv')
reg.to_excel(P4/'corrected_tables'/'regression_metrics_verified.xlsx',index=False)
cls.to_excel(P4/'corrected_tables'/'classification_metrics_verified.xlsx',index=False)
paired=pd.read_csv(P4/'statistical_audit'/'uv1_uv2_statistical_reanalysis.csv')
paired.to_excel(P4/'corrected_tables'/'uv1_uv2_statistical_verified.xlsx',index=False)
# participant error verified workbook
with pd.ExcelWriter(P4/'recalculated_metrics'/'participant_error_analysis_verified.xlsx') as w:
    pred=pd.read_csv(P3/'predictions/outer_test_predictions_all.csv')
    for task in ['reg','cls']:
        t=pred[pred.task==task]
        rows=[]
        for (model,pid),g in t.groupby(['model','participant_id']):
            r={'task':task,'model':model,'participant_id':int(pid),'n_eyes':len(g)}
            if task=='reg':
                err=np.abs(g.y_pred-g.y_true); r.update({'MAE':err.mean(),'RMSE':np.sqrt(((g.y_pred-g.y_true)**2).mean()),'MedianAE':err.median(),'within_0.25D':(err<=0.25).mean(),'within_0.50D':(err<=0.5).mean()})
            else:
                r.update({'Accuracy':(g.y_pred==g.y_true).mean(),'Brier':((g.y_prob-g.y_true)**2).mean()})
            rows.append(r)
        pd.DataFrame(rows).to_excel(w,task,index=False)
shutil.copy2(P4/'recalculated_metrics'/'participant_error_analysis_verified.xlsx', P4/'table_audit'/'participant_error_analysis_verified.xlsx')
print('ok')
