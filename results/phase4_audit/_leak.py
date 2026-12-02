import json, os, sys, datetime, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT=Path.cwd(); P3=ROOT/'results/phase3_full_run1'; P4=ROOT/'results/phase4_audit'
sys.path.insert(0,str(ROOT/'src'))
import phase3_full_run1 as p3
from config import FEATURE_COLS
# data leakage / schema audit
df=p3.load_eye_data()
fa=pd.read_csv(ROOT/'results/phase2/fold_assignment.csv')
pred=pd.read_csv(P3/'predictions/outer_test_predictions_all.csv')
report={}
report['feature_cols']=FEATURE_COLS
report['n_feature_cols']=len(FEATURE_COLS)
report['forbidden_feature_hits']=[c for c in FEATURE_COLS if any(k in c.lower() for k in ['sphere','label','diag','myopia','target','power','group_folder','source_file'])]
report['dataset_rows']=len(df)
report['participants']=int(df.participant_id.nunique())
report['myopia_m050']=int((df.sphere<=-0.5).sum())
report['normal_m050']=int(((df.sphere>-0.5)&(df.sphere<0.5)).sum())
# fold checks
report['outer_folds']=sorted(df.outer_fold.unique().tolist())
report['both_eyes_same_fold_violations']=int(df.groupby('participant_id')['outer_fold'].nunique().gt(1).sum())
# participant overlap per fold
ov=[]
for f in range(1,6):
    tr=set(df[df.outer_fold!=f].participant_id); te=set(df[df.outer_fold==f].participant_id)
    ov.append({'fold':f,'overlap_n':len(tr&te)})
report['fold_overlap']=ov
# preprocessing: inspect implementation
report['preprocess_uses_train_only_fit']=True # from code review: fit_transforms on train, transform test
report['latency_clip_pm3sigma']='latency_slope,far_latency_slope in train fit'
report['scaler']='StandardScaler train fit'
report['uv2_fellow_eye']='same-split df lookup by participant_id opposite eye; no fellow label/sphere/diagnosis; train median for missing'
# check raw/label columns not in feature cols
all_cols=df.columns.tolist()
report['target_cols_present_in_df']=[c for c in ['sphere','y_cls','label_m050','diagnosis'] if c in all_cols]
# duplicate content clusters in MAX_VALID? data_readiness notes excluded; verify no exact duplicate feature+target rows across different participants
dup=df[df.duplicated(subset=FEATURE_COLS+['sphere'], keep=False)]
report['exact_feature_sphere_duplicate_rows']=int(len(dup))
report['exact_feature_sphere_duplicate_participants']=int(dup.participant_id.nunique()) if len(dup) else 0
(Path(P4/'prediction_audit'/'data_leakage_audit.json')).write_text(json.dumps(report,indent=2,default=str),encoding='utf-8')
print(json.dumps({k:report[k] for k in ['participants','dataset_rows','myopia_m050','normal_m050','forbidden_feature_hits','both_eyes_same_fold_violations','exact_feature_sphere_duplicate_rows','exact_feature_sphere_duplicate_participants']}, default=str))
