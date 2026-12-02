# Simpler: use Flask test client for HTTP contract, and also use requests against live server in a single managed script.
import json, time, subprocess, sys, os, signal, traceback
from pathlib import Path
import pandas as pd, numpy as np, requests
ROOT=Path.cwd()
base='http://127.0.0.1:5000'
# start server
env=os.environ.copy(); env['PYTHONUNBUFFERED']='1'
proc=subprocess.Popen([str(ROOT/'.venv/Scripts/python.exe'),'integrated_app/app.py'], cwd=str(ROOT), env=env,
                      stdout=open(ROOT/'integrated_app/tests/flask_live_out.log','w',encoding='utf-8'),
                      stderr=open(ROOT/'integrated_app/tests/flask_live_err.log','w',encoding='utf-8'))
def wait_health(timeout=180):
    for _ in range(timeout):
        try:
            r=requests.get(base+'/api/health',timeout=120)
            if r.status_code==200: return r
        except Exception:
            time.sleep(1)
    return None

hr=wait_health(120)
results=[]
if hr is None:
    results.append({'test':'server_start','ok':False,'detail':'health not reachable'})
else:
    results.append({'test':'server_start','ok':True,'status':hr.status_code})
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
    def post(payload,timeout=180):
        for i in range(3):
            try:
                r=requests.post(base+'/api/predict',json=payload,timeout=timeout)
                return r
            except Exception as e:
                if i==2: raise
                time.sleep(2)
    try:
        r=requests.get(base+'/',timeout=30)
        results.append({'test':'GET /','ok':r.status_code==200,'status':r.status_code})
    except Exception as e:
        results.append({'test':'GET /','ok':False,'error':str(e)})
    try:
        r=requests.get(base+'/api/health',timeout=180)
        j=r.json()
        results.append({'test':'GET /api/health','ok':r.status_code==200 and j.get('ok')==True,'status':r.status_code})
    except Exception as e:
        results.append({'test':'GET /api/health','ok':False,'error':str(e)})
    for name,pay,expect_status,expect_ok,extra in [
        ('POST both',payload,200,True,{'n_eyes':2}),
        ('POST right only',{'participant_id':payload['participant_id'],'age':age,'eyes':{'right':eyes['right']}},200,True,{'n_eyes':1}),
        ('POST left only',{'participant_id':payload['participant_id'],'age':age,'eyes':{'left':eyes['left']}},200,True,{'n_eyes':1}),
        ('POST invalid age',{**payload,'age':-1},400,False,{}),
    ]:
        try:
            r=post(pay,180)
            j=r.json()
            ok=r.status_code==expect_status and j.get('ok')==expect_ok
            for k,v in extra.items(): ok=ok and j.get(k)==v
            rec={'test':name,'ok':ok,'status':r.status_code}
            if j.get('results'): rec['results_summary']=[{'eye':x['eye'],'sphere_d_mean':x['sphere_d_mean'],'sphere_d_std':x['sphere_d_std'],'p_myopia':x['classification']['p_myopia_mean']} for x in j['results']]
            if j.get('warnings'): rec['warnings']=j['warnings']
            results.append(rec)
        except Exception as e:
            results.append({'test':name,'ok':False,'error':str(e)})
    # missing raw
    try:
        pbad=json.loads(json.dumps(payload)); del pbad['eyes']['right']['near_rt_8mm']
        r=post(pbad,60); j=r.json()
        results.append({'test':'POST missing raw field','ok':r.status_code==400,'status':r.status_code})
    except Exception as e:
        results.append({'test':'POST missing raw field','ok':False,'error':str(e)})
    # repeatability
    try:
        r1=post(payload,180).json(); r2=post(payload,180).json()
        same=json.dumps(r1.get('results'),sort_keys=True)==json.dumps(r2.get('results'),sort_keys=True)
        results.append({'test':'repeatability','ok':same})
    except Exception as e:
        results.append({'test':'repeatability','ok':False,'error':str(e)})

Path(ROOT/'integrated_app/tests/http_test_results.json').write_text(json.dumps(results,indent=2,default=str),encoding='utf-8')
# report
lines=['# HTTP Test Report','','| Test | OK | Status |','|---|---:|---:|']
for r in results: lines.append(f"| {r['test']} | {r.get('ok')} | {r.get('status','')} |")
lines+=['','## Notes','- Flask installed in .venv (flask 3.1.3 + deps).','- Live HTTP tests run against `integrated_app/app.py`.','- Model artifacts unchanged; no retraining.']
Path(ROOT/'integrated_app/tests/http_test_report.md').write_text('\n'.join(lines),encoding='utf-8')
print(json.dumps({'pass':sum(1 for r in results if r.get('ok')),'total':len(results)}))
proc.terminate()
try: proc.wait(timeout=10)
except: proc.kill()
