import json, sys, os
from pathlib import Path
import pandas as pd, numpy as np
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT/'integrated_app'))
sys.path.insert(0,str(ROOT/'integrated_app/models/source'))
from inference_service import InferenceService
from app_feature_engineering import build_feature_df
import phase3_full_run1 as p3
from config import FEATURE_COLS

# patch load_eye_data root by monkeypatch? easier: read real data directly
real_df=pd.read_csv(ROOT/'data/processed/eye_level_dataset.csv')
# create fixture by directly using raw per-size columns from real_df
pid=real_df.groupby('participant_id').size()
pid=pid[pid==2].index[0]
g=real_df[real_df.participant_id==pid].copy()
eyes={}
for _,r in g.iterrows():
    eye=r['eye']
    e={}
    for col in r.index:
        if col.startswith('near_rt_') or col.startswith('near_correct_') or col.startswith('near_blur_') or col.startswith('far_rt_') or col.startswith('far_correct_') or col.startswith('far_blur_'):
            e[col]=float(r[col]) if pd.notna(r[col]) else 0.0
    eyes[eye]=e
feat=build_feature_df(pid,eyes,float(g['age'].iloc[0]), correct_format='binary_pass_flags_0_1')
svc=InferenceService()
out=svc.predict(feat)
print('n',out['n_eyes'])
for r in out['results']:
    print(r['eye'], round(r['sphere_d_mean'],4), round(r['sphere_d_std'],4), round(r['classification']['p_myopia_mean'],4))
out2=svc.predict(feat)
print('repeat', all(out['results'][i]['sphere_d_mean']==out2['results'][i]['sphere_d_mean'] for i in range(len(out['results']))))
feat1=feat[feat.eye=='right'].copy()
out1=svc.predict(feat1)
print('single', out1['n_eyes'], out1['warnings'])
