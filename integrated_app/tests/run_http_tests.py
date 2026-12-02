import json, sys, time
from pathlib import Path
import requests, pandas as pd
ROOT=Path.cwd()
base='http://127.0.0.1:5000'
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
payload={'participant_id':str(pid),'age':age,'eyes':eyes}

def post_json(url,payload,timeout=180,retries=3):
    last=None
    for i in range(retries):
        try:
            r=requests.post(url,json=payload,timeout=timeout)
            return r, r.json()
        except Exception as e:
            last=e
            time.sleep(2)
    raise last
results=[]
# GET /
r=requests.get(base+'/', timeout=30)
results.append({'test':'GET /','status':r.status_code,'ok':r.status_code==200 and 'VisionScreen' in r.text})
# GET /api/health
r=requests.get(base+'/api/health', timeout=120)
jh=r.json()
results.append({'test':'GET /api/health','status':r.status_code,'ok':r.status_code==200 and jh.get('ok') is True,'keys':list(jh.keys())})
# POST both eyes
r,jb=post_json(base+'/api/predict', payload, timeout=180)
results.append({'test':'POST /api/predict both','status':r.status_code,'ok':r.status_code==200 and jb.get('ok') and jb.get('n_eyes')==2,'n_eyes':jb.get('n_eyes'),'results':[{'eye':x['eye'],'sphere':x['sphere_d_mean'],'sphere_std':x['sphere_d_std'],'p_myopia':x['classification']['p_myopia_mean']} for x in jb.get('results',[])]})
# right only
pr={'participant_id':payload['participant_id'],'age':age,'eyes':{'right':eyes['right']},'correct_format':payload.get('correct_format','binary_pass_flags_0_1')}
r,jr=post_json(base+'/api/predict', pr, timeout=180)
results.append({'test':'POST right only','status':r.status_code,'ok':r.status_code==200 and jr.get('ok') and jr.get('n_eyes')==1,'warnings':jr.get('warnings')})
# left only
pl={'participant_id':payload['participant_id'],'age':age,'eyes':{'left':eyes['left']},'correct_format':payload.get('correct_format','binary_pass_flags_0_1')}
r,jl=post_json(base+'/api/predict', pl, timeout=180)
results.append({'test':'POST left only','status':r.status_code,'ok':r.status_code==200 and jl.get('ok') and jl.get('n_eyes')==1,'warnings':jl.get('warnings')})
# invalid
pinv=dict(payload); pinv={**payload,'age':-1}
r,_j=post_json(base+'/api/predict', pinv, timeout=60)
results.append({'test':'POST invalid age','status':r.status_code,'ok':r.status_code==400})
# missing field
pbad=json.loads(json.dumps(payload)); del pbad['eyes']['right']['near_rt_8mm']
r,_j=post_json(base+'/api/predict', pbad, timeout=60)
results.append({'test':'POST missing raw field','status':r.status_code,'ok':r.status_code==400})
# repeatability
_,r1=post_json(base+'/api/predict', payload, timeout=180)
_,r2=post_json(base+'/api/predict', payload, timeout=180)
same=json.dumps(r1.get('results'),sort_keys=True)==json.dumps(r2.get('results'),sort_keys=True)
results.append({'test':'repeatability','ok':same,'status':200})
Path(ROOT/'integrated_app/tests/http_test_results.json').write_text(json.dumps(results,indent=2,default=str),encoding='utf-8')
print(json.dumps({'pass':sum(1 for x in results if x['ok']),'total':len(results)}, indent=2))
for x in results: print(x['test'],x['ok'],x['status'])
