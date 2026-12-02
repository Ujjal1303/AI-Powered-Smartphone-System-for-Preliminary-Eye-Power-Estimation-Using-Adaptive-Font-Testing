import json, time, subprocess, os, signal, requests
from pathlib import Path
import pandas as pd
ROOT=Path.cwd(); base='http://127.0.0.1:5000'
env=os.environ.copy(); env['PYTHONUNBUFFERED']='1'
py=str(ROOT/'.venv/Scripts/python.exe')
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
tests=[
 ('GET /','GET','/',None),
 ('GET /api/health','GET','/api/health',None),
 ('POST both','POST','/api/predict',payload),
 ('POST right only','POST','/api/predict',{'participant_id':payload['participant_id'],'age':age,'eyes':{'right':eyes['right']}}),
 ('POST left only','POST','/api/predict',{'participant_id':payload['participant_id'],'age':age,'eyes':{'left':eyes['left']}}),
 ('POST invalid age','POST','/api/predict',{**payload,'age':-1}),
 ('POST missing raw field','POST','/api/predict',(lambda p:(p['eyes']['right'].__delitem__('near_rt_8mm'),p)[1])(json.loads(json.dumps(payload)))),
 ('repeatability 1','POST','/api/predict',payload),
 ('repeatability 2','POST','/api/predict',payload),
]
results=[]; rep1=None
for name,method,path,body in tests:
    proc=subprocess.Popen([py,'integrated_app/app.py'],cwd=str(ROOT),env=env,stdout=subprocess.DEVNULL,stderr=open(ROOT/'integrated_app/tests/flask_last_err.log','w',encoding='utf-8'))
    # wait
    ready=False
    for _ in range(120):
        try:
            r=requests.get(base+'/api/health',timeout=120)
            if r.status_code==200: ready=True; break
        except Exception:
            time.sleep(1)
    if not ready:
        results.append({'test':name,'ok':False,'error':'server_not_ready'}); proc.kill(); continue
    try:
        if method=='GET':
            r=requests.get(base+path,timeout=120)
        else:
            r=requests.post(base+path,json=body,timeout=180)
        ok=r.status_code<500
        rec={'test':name,'ok':ok,'status':r.status_code}
        try: j=r.json()
        except: j=None
        if name=='POST both' and j: rec['n_eyes']=j.get('n_eyes'); rec['summary']=[{'eye':x['eye'],'sphere':x['sphere_d_mean'],'p_myopia':x['classification']['p_myopia_mean']} for x in j.get('results',[])]
        if name in ('POST right only','POST left only') and j: rec['n_eyes']=j.get('n_eyes'); rec['warnings']=j.get('warnings')
        if name=='POST invalid age': rec['ok']=r.status_code==400
        if name=='POST missing raw field': rec['ok']=r.status_code==400
        if name=='repeatability 1': rep1=j
        if name=='repeatability 2': rec['ok']=json.dumps(rep1.get('results'),sort_keys=True)==json.dumps(j.get('results'),sort_keys=True)
        results.append(rec)
    except Exception as e:
        results.append({'test':name,'ok':False,'error':str(e)})
    proc.terminate()
    try: proc.wait(timeout=10)
    except: proc.kill()
# collapse repeatability
final=[]
for r in results:
    if r['test']=='repeatability 1': continue
    if r['test']=='repeatability 2': r['test']='repeatability'
    final.append(r)
Path(ROOT/'integrated_app/tests/http_test_results.json').write_text(json.dumps(final,indent=2,default=str),encoding='utf-8')
print(sum(1 for r in final if r.get('ok')), '/', len(final))
for r in final: print(r['test'], r.get('ok'))
