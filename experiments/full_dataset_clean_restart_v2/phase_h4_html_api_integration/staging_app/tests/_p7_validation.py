# Validation/error checks via Flask test client
import json, sys, os
from pathlib import Path
import pandas as pd
ROOT=Path.cwd(); sys.path.insert(0,str(ROOT/'integrated_app')); sys.path.insert(0,str(ROOT/'integrated_app/models/source'))
from app import app
real_df=pd.read_csv(ROOT/'data/processed/eye_level_dataset.csv')
pid=int(real_df.groupby('participant_id').size()[lambda s:s==2].index[0])
g=real_df[real_df.participant_id==pid].copy(); age=float(g['age'].iloc[0])
def row_to_eye(r):
    e={}
    for col in r.index:
        if col.startswith(('near_rt_','near_correct_','near_blur_','far_rt_','far_correct_','far_blur_')):
            e[col]=float(r[col]) if pd.notna(r[col]) else None
    return e
eyes={r['eye']:row_to_eye(r) for _,r in g.iterrows()}
base={'participant_id':str(pid),'age':age,'eyes':eyes,'correct_format':'binary_pass_flags_0_1'}
cases=[]
with app.test_client() as c:
    def add(name,payload,expect):
        r=c.post('/api/predict',json=payload)
        j=r.get_json(silent=True) or {}
        cases.append({'name':name,'status':r.status_code,'ok':r.status_code==expect,'detail':(j.get('detail') or j.get('error'))})
    add('missing participant_id',{**base,'participant_id':''},400)
    add('missing age',{k:v for k,v in base.items() if k!='age'},400)
    bad= json.loads(json.dumps(base)); bad['eyes']['right']['near_rt_8mm']=None; add('null required field',bad,400)
    bad= json.loads(json.dumps(base)); del bad['eyes']['right']['near_rt_8mm']; add('missing required field',bad,400)
    add('bad eye key',{'participant_id':'x','age':30,'eyes':{'middle':eyes['right']}},400)
    add('no eyes',{'participant_id':'x','age':30,'eyes':{}},400)
    add('age out of range', {**base,'age':3},400)
    bad= json.loads(json.dumps(base)); bad['eyes']['right']['near_correct_8mm']=-1; add('negative correct',bad,400)
    # behavior after restart simulated by new test client? app singleton persists in process; restart simulated separately.
    r=c.post('/api/predict',json=base)
    cases.append({'name':'valid both','status':r.status_code,'ok':r.status_code==200})
print(json.dumps({'pass':sum(1 for x in cases if x['ok']),'total':len(cases),'cases':cases},indent=2))
