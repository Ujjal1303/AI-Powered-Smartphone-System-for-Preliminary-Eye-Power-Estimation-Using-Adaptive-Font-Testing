import json, time, subprocess, os, sys, requests, signal
from pathlib import Path
import pandas as pd
ROOT=Path.cwd(); base='http://127.0.0.1:5000'; py=str(ROOT/'.venv/Scripts/python.exe')
env=os.environ.copy(); env['PYTHONUNBUFFERED']='1'
# prepare payload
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

proc=subprocess.Popen([py,'integrated_app/app.py'],cwd=str(ROOT),env=env,stdout=open(ROOT/'integrated_app/tests/phase7_flask_out.log','w',encoding='utf-8'),stderr=open(ROOT/'integrated_app/tests/phase7_flask_err.log','w',encoding='utf-8'))
for _ in range(120):
    try:
        if requests.get(base+'/api/health',timeout=30).status_code==200: break
    except Exception: time.sleep(1)
# consecutive requests in one process
res=[]
for i in range(1,11):
    try:
        r=requests.get(base+'/api/health',timeout=120)
        res.append({'i':i,'path':'/api/health','status':r.status_code,'ok':r.json().get('ok')})
    except Exception as e:
        res.append({'i':i,'path':'/api/health','error':str(e)})
        break
for i in range(1,6):
    try:
        r=requests.post(base+'/api/predict',json=payload,timeout=180)
        j=r.json()
        res.append({'i':i,'path':'/api/predict','status':r.status_code,'ok':j.get('ok'),'n_eyes':j.get('n_eyes')})
    except Exception as e:
        res.append({'i':i,'path':'/api/predict','error':str(e)})
        break
Path(ROOT/'integrated_app/tests/phase7_consecutive.json').write_text(json.dumps(res,indent=2),encoding='utf-8')
print(json.dumps({'total':len(res),'errors':sum(1 for r in res if 'error' in r)}))
proc.terminate()
try: proc.wait(timeout=10)
except: proc.kill()
