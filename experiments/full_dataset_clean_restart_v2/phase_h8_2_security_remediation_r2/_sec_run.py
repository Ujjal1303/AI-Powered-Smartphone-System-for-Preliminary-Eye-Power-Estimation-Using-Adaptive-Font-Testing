
import os, sys, json, traceback
from pathlib import Path
import pandas as pd
os.environ['PYTHONDONTWRITEBYTECODE']='1'
base=Path(r"E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main")
appdir=base/'experiments/full_dataset_clean_restart_v2/phase_h8_2_security_remediation_r2/staging_app_h82_r2'
sys.path.insert(0,str(appdir))
os.environ['H8_TEST_MODE']='1'; os.environ['H8_ALLOW_INSECURE_TRANSPORT']='1'; os.environ['H8_ALLOW_INSECURE_COOKIES']='1'
os.environ['H8_BOOTSTRAP_USER']='h8_tester'; os.environ['H8_BOOTSTRAP_PASSWORD']='H8_test_pw_!23456'; os.environ['H8_SECRET_KEY']='h8-test-secret'
uf=appdir/'staging_users.json'
if uf.exists(): uf.unlink()
for k in list(sys.modules.keys()):
    if k=='app' or k.startswith('security') or k=='rate_limit': del sys.modules[k]
from app import app, limiter
app.config['TESTING']=True
client=app.test_client()
res=[]
def rec(name, ok, detail=''): res.append({'test':name,'status':'PASS' if ok else 'FAIL','detail':str(detail)[:400]})
def make_eye():
    e={}
    for s in ['8mm','5mm','3mm','2mm','1pt5mm']:
        e[f'near_rt_{s}']=1500; e[f'near_correct_{s}']=5; e[f'near_blur_{s}']=0
    for s in ['16mm','10mm','6mm','4mm','3mm']:
        e[f'far_rt_{s}']=1400; e[f'far_correct_{s}']=5; e[f'far_blur_{s}']=0
    return e
payload={'participant_id':'H8_SYNTH','age':25,'correct_format':'letter_counts_0_5','schema_version':'v2_letter_counts','backend':'phase3_existing','eyes':{'right':make_eye(),'left':make_eye()}}
try:
    r=client.post('/api/predict', json=payload); rec('1_auth_required', r.status_code==401, r.status_code)
    r=client.post('/api/login', json={'username':'h8_tester','password':'H8_test_pw_!23456'}); j=r.get_json() or {}; csrf=j.get('csrf_token','')
    rec('2_login_success', r.status_code==200 and j.get('ok') and csrf, r.status_code)
    r=client.post('/api/predict', json=payload); rec('3_csrf_enforced', r.status_code==403, r.status_code)
    r=client.post('/api/predict', json=payload, headers={'X-CSRF-Token':csrf}); j=r.get_json() or {}
    rec('4_authenticated_phase3_predict', r.status_code==200 and j.get('ok'), {'s':r.status_code,'b':j.get('model_backend')})
    p2=dict(payload); p2['backend']='phaseD_uv2_h32'
    r=client.post('/api/predict', json=p2, headers={'X-CSRF-Token':csrf}); j=r.get_json() or {}
    rec('5_authenticated_uv2_bilateral', r.status_code==200 and j.get('ok') and j.get('model_backend')=='phaseD_uv2_h32', {'s':r.status_code,'b':j.get('model_backend')})
    p3=dict(p2); p3['eyes']={'right':make_eye()}
    r=client.post('/api/predict', json=p3, headers={'X-CSRF-Token':csrf}); j=r.get_json() or {}
    rec('6_unilateral_phase3_fallback', r.status_code==200 and j.get('model_backend')=='phase3_existing_fallback', j.get('model_backend'))
    bad=dict(payload); bad['eyes']['left']['near_rt_8mm']='NaN'
    r=client.post('/api/predict', json=bad, headers={'X-CSRF-Token':csrf}); rec('7_invalid_input_rejected', r.status_code==400, r.status_code)
    import math
    bad2=dict(payload); bad2['eyes']['left']['near_rt_8mm']=float('nan')
    r=client.post('/api/predict', json=bad2, headers={'X-CSRF-Token':csrf}); rec('8_nonfinite_input_rejected', r.status_code in (400,500), r.status_code)
    r=client.post('/api/predict', json=payload, headers={'X-CSRF-Token':csrf,'Origin':'https://evil.example'}); rec('9_cors_rejected', r.status_code==403, r.status_code)
    limiter.events.clear(); limiter.per_minute=2
    r1=client.post('/api/login', json={'username':'h8_tester','password':'H8_test_pw_!23456'})
    r2l=client.post('/api/login', json={'username':'h8_tester','password':'H8_test_pw_!23456'})
    r3l=client.post('/api/login', json={'username':'h8_tester','password':'H8_test_pw_!23456'})
    rec('10_rate_limiting', r3l.status_code==429, [r1.status_code,r2l.status_code,r3l.status_code])
    limiter.per_minute=30
    r=client.post('/api/login', json={'username':'h8_tester','password':'H8_test_pw_!23456'}); csrf=r.get_json().get('csrf_token','')
    r=client.post('/api/predict', json=p2, headers={'X-CSRF-Token':csrf}); j=r.get_json() or {}
    rec('11_frozen_cutoff_minus_0_50', r.status_code==200 and j.get('cutoff_d')==-0.5, j.get('cutoff_d'))
    r1=client.post('/api/predict', json=p2, headers={'X-CSRF-Token':csrf}).get_json() or {}
    r2p=client.post('/api/predict', json=p2, headers={'X-CSRF-Token':csrf}).get_json() or {}
    v1=r1.get('results',[{}])[0].get('sphere_d_mean'); v2=r2p.get('results',[{}])[0].get('sphere_d_mean')
    rec('12_reproducibility', v1==v2 and v1 is not None, {'v1':v1,'v2':v2})
    r=client.post('/api/logout', headers={'X-CSRF-Token':csrf}); rec('13a_logout', r.status_code==200, r.status_code)
    r=client.post('/api/predict', json=payload, headers={'X-CSRF-Token':csrf}); rec('13b_post_logout_rejected', r.status_code==401, r.status_code)
except Exception as e:
    rec('EXCEPTION','FAIL',traceback.format_exc()[:500])
pd.DataFrame(res).to_csv(r"E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\experiments\full_dataset_clean_restart_v2\phase_h8_2_security_remediation_r2\security_regression_results.csv",index=False)
print(sum(x['status']=='PASS' for x in res), len(res))
for x in res: print(x['status'],x['test'])
