import json, sys, os
from pathlib import Path
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT/'integrated_app'))
sys.path.insert(0,str(ROOT/'integrated_app/models/source'))
from inference_service import InferenceService
from app_feature_engineering import build_feature_df
import pandas as pd
import phase3_full_run1 as p3
from config import FEATURE_COLS

svc=InferenceService()
h=svc.health()
print('health_ok', h['status'])
# build fixture from existing data (not fabricated clinical)
df=p3.load_eye_data()
pid=df.groupby('participant_id').size()
pid=pid[pid==2].index[0]
g=df[df.participant_id==pid].copy()
# build payload-like eyes
eyes={}
for _,r in g.iterrows():
    eye=r['eye']
    e={}
    for col in r.index:
        if col.startswith('near_rt_') or col.startswith('near_correct_') or col.startswith('near_blur_') or col.startswith('far_rt_') or col.startswith('far_correct_') or col.startswith('far_blur_'):
            e[col]=float(r[col]) if pd.notna(r[col]) else 0.0
    eyes[eye]=e
feat=build_feature_df(pid,eyes,float(g['age'].iloc[0]), correct_format='binary_pass_flags_0_1')
out=svc.predict(feat)
print('pred_ok', out['n_eyes'], len(out['results']))
for r in out['results']:
    print(r['eye'], r['sphere_d_mean'], r['sphere_d_std'], r['classification']['p_myopia_mean'])
# repeatability
out2=svc.predict(feat)
print('repeat', out['results'][0]['sphere_d_mean']==out2['results'][0]['sphere_d_mean'])
# single eye
feat1=feat[feat.eye=='right'].copy()
out1=svc.predict(feat1)
print('single_eye_ok', out1['n_eyes'], len(out1['warnings']))

