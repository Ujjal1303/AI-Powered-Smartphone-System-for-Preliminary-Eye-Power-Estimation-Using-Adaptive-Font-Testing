import json, warnings, math, datetime, hashlib, os, sys
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
ROOT=Path.cwd(); P3=ROOT/'results/phase3_full_run1'; P4=ROOT/'results/phase4_audit'
sys.path.insert(0,str(ROOT/'src'))
import phase3_full_run1 as p3
from config import FEATURE_COLS
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, median_absolute_error, accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, average_precision_score, brier_score_loss, confusion_matrix

pred=pd.read_csv(P3/'predictions/outer_test_predictions_all.csv')
fa=pd.read_csv(ROOT/'results/phase2/fold_assignment.csv')
fa['participant_id']=fa['participant_id'].astype(int); fa['eye']=fa['eye'].astype(str).str.lower()
df=p3.load_eye_data()

# basic integrity
audit={}
audit['n_rows']=len(pred)
audit['expected']=291*14
audit['n_unique_eye_rows']=int(pred[['participant_id','eye']].drop_duplicates().shape[0])
audit['participants']=int(pred.participant_id.nunique())
audit['tasks']=sorted(pred.task.unique())
audit['models_by_task']={t:sorted(pred[pred.task==t].model.unique()) for t in audit['tasks']}
audit['duplicates']=int(pred.duplicated(['task','model','outer_fold','participant_id','eye']).sum())
# per model/task count
counts=pred.groupby(['task','model']).size().reset_index(name='n')
audit['count_min']=int(counts.n.min()); audit['count_max']=int(counts.n.max())
# one prediction per eye per model/task/fold?
per=pred.groupby(['task','model','participant_id','eye']).size()
audit['per_eye_per_modeltask_max']=int(per.max())

# fold assignment correctness
m=pred.merge(fa[['participant_id','eye','outer_fold']].rename(columns={'outer_fold':'assigned'}),on=['participant_id','eye'],how='left')
audit['missing_assignment']=int(m.assigned.isna().sum())
audit['fold_mismatch']=int((m.assigned.notna() & (m.outer_fold!=m.assigned)).sum())

# participant leakage
leak_rows=[]
for fold in range(1,6):
    tr=set(df[df.outer_fold!=fold].participant_id); te=set(df[df.outer_fold==fold].participant_id)
    ov=tr&te
    if ov: leak_rows.append({'fold':fold,'overlap':sorted(list(ov))})
audit['participant_overlap']=leak_rows
# both eyes same fold
eye_fold=df.groupby('participant_id')['outer_fold'].nunique()
audit['participants_split_across_folds']=int((eye_fold>1).sum())

# target checks
mt=pred.merge(df[['participant_id','eye','sphere','y_cls']],on=['participant_id','eye'],how='left',suffixes=('','_src'))
audit['sphere_true_mismatch']=int((np.abs(mt['y_true'].where(mt.task=='reg')-mt['sphere'])>1e-9).fillna(False).sum())
audit['cls_true_mismatch']=int((mt['y_true'].where(mt.task=='cls')-mt['y_cls']).fillna(0).abs().sum())
# -0.50 def
calc_cls=(mt['sphere']<=-0.5).astype(int)
audit['cls_def_mismatch']=int((mt.loc[mt.task=='cls','y_true_cls'].astype(int)!=calc_cls.loc[mt.task=='cls']).sum())

# missing/infinite
for c in ['y_true','y_pred','y_prob','sphere_true']:
    audit[f'{c}_nan']=int(pd.to_numeric(pred[c],errors='coerce').isna().sum()) if c in pred.columns else None
    audit[f'{c}_inf']=int(np.isinf(pd.to_numeric(pred[c],errors='coerce').fillna(0)).sum()) if c in pred.columns else None
# y_prob nan expected for reg? check
audit['reg_y_prob_nan']=int(pred[pred.task=='reg']['y_prob'].isna().sum())
audit['cls_y_prob_nan']=int(pred[pred.task=='cls']['y_prob'].isna().sum())

# feature/target leakage in model input? inspect train script feature use
audit['feature_cols']=FEATURE_COLS
audit['forbidden_in_features']=[c for c in FEATURE_COLS if any(x in c.lower() for x in ['sphere','label','diagnosis','target','myopia'])]

# report
(P4/'prediction_audit'/'prediction_integrity_summary.json').write_text(json.dumps(audit,indent=2,default=str),encoding='utf-8')
pd.DataFrame([audit]).to_csv(P4/'prediction_audit'/'prediction_integrity_summary.csv',index=False)
print(json.dumps(audit,default=str))
