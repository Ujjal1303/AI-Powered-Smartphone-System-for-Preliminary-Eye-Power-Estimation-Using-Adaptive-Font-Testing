import json, time, subprocess, os, sys, requests, signal
from pathlib import Path
import pandas as pd
ROOT=Path.cwd(); py=str(ROOT/'.venv/Scripts/python.exe'); base='http://127.0.0.1:5000'
env=os.environ.copy(); env['PYTHONUNBUFFERED']='1'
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
payload_r={'participant_id':str(pid),'age':age,'eyes':{'right':eyes['right']}}
payload_l={'participant_id':str(pid),'age':age,'eyes':{'left':eyes['left']}}

def start_server():
    proc=subprocess.Popen([py,'integrated_app/serve_waitress.py'],cwd=str(ROOT),env=env,stdout=open(ROOT/'integrated_app/tests/phase8_waitress_out.log','w',encoding='utf-8'),stderr=open(ROOT/'integrated_app/tests/phase8_waitress_err.log','w',encoding='utf-8'))
    for _ in range(180):
        try:
            r=requests.get(base+'/api/health',timeout=30)
            if r.status_code==200: return proc
        except Exception:
            time.sleep(1)
    proc.kill(); raise RuntimeError('server did not start')

proc=start_server()
results=[]
# 20 GET
for i in range(20):
    try:
        r=requests.get(base+'/api/health',timeout=60)
        results.append({'group':'health20','i':i+1,'status':r.status_code,'ok':r.status_code==200 and r.json().get('ok')==True})
    except Exception as e:
        results.append({'group':'health20','i':i+1,'ok':False,'error':str(e)})
# 10 POST
for i in range(10):
    try:
        r=requests.post(base+'/api/predict',json=payload,timeout=180)
        j=r.json()
        results.append({'group':'predict10','i':i+1,'status':r.status_code,'ok':r.status_code==200 and j.get('ok') and j.get('n_eyes')==2})
    except Exception as e:
        results.append({'group':'predict10','i':i+1,'ok':False,'error':str(e)})
# both/right/left/invalid/repeat
for name,pay,exp_status,exp_ok in [
    ('both',payload,200,True),('right_only',payload_r,200,True),('left_only',payload_l,200,True),
    ('invalid_age',{**payload,'age':-1},400,False), ('missing_raw',(lambda p:(p['eyes']['right'].__delitem__('near_rt_8mm'),p)[1])(json.loads(json.dumps(payload))),400,False)
]:
    try:
        r=requests.post(base+'/api/predict',json=pay,timeout=180); j=r.json()
        ok=r.status_code==exp_status and j.get('ok')==exp_ok
        if name in ('right_only','left_only'): ok=ok and j.get('n_eyes')==1
        rec={'group':'functional','name':name,'status':r.status_code,'ok':ok}
        if j.get('results'): rec['summary']=[{'eye':x['eye'],'sphere':x['sphere_d_mean'],'p':x['classification']['p_myopia_mean']} for x in j['results']]
        results.append(rec)
    except Exception as e:
        results.append({'group':'functional','name':name,'ok':False,'error':str(e)})
# repeatability same process
try:
    r1=requests.post(base+'/api/predict',json=payload,timeout=180).json()
    r2=requests.post(base+'/api/predict',json=payload,timeout=180).json()
    same=json.dumps(r1.get('results'),sort_keys=True)==json.dumps(r2.get('results'),sort_keys=True)
    results.append({'group':'functional','name':'repeatability_same_process','ok':same})
except Exception as e:
    results.append({'group':'functional','name':'repeatability_same_process','ok':False,'error':str(e)})

proc.terminate()
try: proc.wait(timeout=15)
except: proc.kill()
# restart repeatability
outs=[]
for run in range(2):
    proc=start_server()
    try:
        r=requests.post(base+'/api/predict',json=payload,timeout=180).json()
        outs.append({'run':run+1,'ok':r.get('ok'),'sphere':r['results'][0]['sphere_d_mean']})
    except Exception as e:
        outs.append({'run':run+1,'ok':False,'error':str(e)})
    proc.terminate(); 
    try: proc.wait(timeout=15)
    except: proc.kill()
results.append({'group':'restart','name':'repeatability_after_restart','ok':len(outs)==2 and outs[0].get('sphere')==outs[1].get('sphere') and outs[0].get('ok'), 'runs':outs})

Path(ROOT/'integrated_app/tests/phase8_http_results.json').write_text(json.dumps(results,indent=2,default=str),encoding='utf-8')
print(json.dumps({'total':len(results),'pass':sum(1 for r in results if r.get('ok'))}))
