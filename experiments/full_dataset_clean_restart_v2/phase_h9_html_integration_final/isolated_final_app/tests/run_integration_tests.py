import json, os, sys, traceback, time, subprocess, signal
from pathlib import Path
import numpy as np, pandas as pd, requests
ROOT=Path.cwd()
# build comprehensive tests using Flask test client (no server needed)
sys.path.insert(0,str(ROOT/'integrated_app'))
sys.path.insert(0,str(ROOT/'integrated_app/models/source'))
from app import app, get_service
from app_feature_engineering import build_feature_df
from inference_service import InferenceService
from config import FEATURE_COLS
import phase3_full_run1 as p3

report=[]
def rec(name, status, detail):
    report.append({'test':name,'status':status,'detail':detail})
    print(name, status)

real_df=pd.read_csv(ROOT/'data/processed/eye_level_dataset.csv')
# pick participant with both eyes
pid=real_df.groupby('participant_id').size(); pid=pid[pid==2].index[0]
g=real_df[real_df.participant_id==pid].copy()
age=float(g['age'].iloc[0])
def row_to_eye(r):
    e={}
    for col in r.index:
        if col.startswith(('near_rt_','near_correct_','near_blur_','far_rt_','far_correct_','far_blur_')):
            e[col]=float(r[col]) if pd.notna(r[col]) else None
    return e
eyes={r['eye']:row_to_eye(r) for _,r in g.iterrows()}
payload={'participant_id':str(int(pid)),'age':age,'eyes':eyes,'correct_format':'binary_pass_flags_0_1'}

client=app.test_client()
# health
r=client.get('/api/health')
rec('api_health', 'PASS' if r.status_code==200 and r.get_json().get('ok') else 'FAIL', {'status':r.status_code,'ok':r.get_json().get('ok')})

# both-eye
r=client.post('/api/predict', json=payload)
data=r.get_json()
ok=r.status_code==200 and data.get('ok') and data.get('n_eyes')==2
rec('both_eye_prediction', 'PASS' if ok else 'FAIL', {'status':r.status_code,'n_eyes':data.get('n_eyes'),'errors':data.get('detail') if not ok else None})

# right only
p_r={'participant_id':payload['participant_id'],'age':age,'eyes':{'right':eyes['right']},'correct_format':payload.get('correct_format','binary_pass_flags_0_1')}
r1=client.post('/api/predict', json=p_r); d1=r1.get_json()
rec('right_eye_only', 'PASS' if r1.status_code==200 and d1.get('ok') and d1.get('n_eyes')==1 else 'FAIL', {'status':r1.status_code,'warnings':d1.get('warnings')})

# left only
p_l={'participant_id':payload['participant_id'],'age':age,'eyes':{'left':eyes['left']},'correct_format':payload.get('correct_format','binary_pass_flags_0_1')}
r2=client.post('/api/predict', json=p_l); d2=r2.get_json()
rec('left_eye_only', 'PASS' if r2.status_code==200 and d2.get('ok') and d2.get('n_eyes')==1 else 'FAIL', {'status':r2.status_code,'warnings':d2.get('warnings')})

# missing raw feature
p_bad=json.loads(json.dumps(payload))
del p_bad['eyes']['right']['near_rt_8mm']
r3=client.post('/api/predict', json=p_bad); d3=r3.get_json()
rec('missing_raw_feature', 'PASS' if r3.status_code==400 else 'FAIL', {'status':r3.status_code,'detail':d3.get('detail')})

# invalid input
p_inv=json.loads(json.dumps(payload)); p_inv['age']=-1
r4=client.post('/api/predict', json=p_inv); d4=r4.get_json()
rec('invalid_input_age', 'PASS' if r4.status_code==400 else 'FAIL', {'status':r4.status_code,'detail':d4.get('detail')})

# repeatability
r5=client.post('/api/predict', json=payload); d5=r5.get_json()
r6=client.post('/api/predict', json=payload); d6=r6.get_json()
same = json.dumps(d5['results'],sort_keys=True)==json.dumps(d6['results'],sort_keys=True)
rec('repeatability', 'PASS' if same else 'FAIL', {'same':same})

# fresh artifact reload
svc1=InferenceService()
feat=build_feature_df(payload['participant_id'],payload['eyes'],age, correct_format=payload.get('correct_format','binary_pass_flags_0_1'))
o1=svc1.predict(feat)
svc2=InferenceService()
o2=svc2.predict(feat)
same2=json.dumps(o1['results'],sort_keys=True,default=str)==json.dumps(o2['results'],sort_keys=True,default=str)
rec('fresh_artifact_reload', 'PASS' if same2 else 'FAIL', {'same':same2})

# schema/order/model details
cfg=data.get('config_summary',{})
uv2_reg_uniform=cfg.get('reg_uv2',{}).get('uniform',{})
uv2_hetero = not all([uv2_reg_uniform.get('learners',True), uv2_reg_uniform.get('extra_cols',True), uv2_reg_uniform.get('meta_alpha',True)])
rec('uv2_heterogeneity_disclosed', 'PASS' if uv2_hetero and any('heterogeneous' in json.dumps(r) for r in data['results']) else 'FAIL', {'heterogeneous':uv2_hetero})

# check no fabricated fellow eye: single-eye should warn
rec('single_eye_fellow_warning', 'PASS' if any('Single-eye' in w for w in d1.get('warnings',[])) else 'FAIL', d1.get('warnings'))

Path(ROOT/'integrated_app/tests/integration_report.json').write_text(json.dumps(report,indent=2,default=str),encoding='utf-8')
print('TOTAL',len(report),'PASS',sum(1 for r in report if r['status']=='PASS'))
