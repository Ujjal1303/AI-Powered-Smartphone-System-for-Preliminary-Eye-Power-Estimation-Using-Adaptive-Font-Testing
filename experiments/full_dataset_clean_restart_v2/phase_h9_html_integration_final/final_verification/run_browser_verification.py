import json, os, sys, time, subprocess, shutil, traceback
from pathlib import Path
import urllib.request
BASE=Path(r"E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main")
FV=BASE/'experiments/full_dataset_clean_restart_v2/phase_h9_html_integration_final/final_verification'
ISO=BASE/'experiments/full_dataset_clean_restart_v2/phase_h9_html_integration_final/isolated_final_app'
sys.path.insert(0,str(FV)); sys.path.insert(0,str(ISO))
sys.path.insert(0,str(BASE/'experiments/full_dataset_clean_restart_v2/phase_h4_html_api_integration/staging_app'))
from cdp_client import CDP
results=[]
def rec(section,name,status,detail='',evidence=''):
    results.append({'section':section,'test':name,'status':status,'detail':str(detail)[:1000],'evidence':str(evidence)})
    print(status,section,name,flush=True)
def save(): (FV/'_browser_results.json').write_text(json.dumps(results,indent=2,default=str),encoding='utf-8')
env=os.environ.copy(); env['PYTHONDONTWRITEBYTECODE']='1'
server=subprocess.Popen([str(BASE/'.venv/Scripts/python.exe'),'-u',str(FV/'run_isolated_app.py')],cwd=str(ISO),env=env,stdout=open(FV/'server.log','w',encoding='utf-8'),stderr=subprocess.STDOUT)
time.sleep(4)
ok_srv=False
for _ in range(20):
    try: urllib.request.urlopen('http://127.0.0.1:5071/',timeout=2).read(); ok_srv=True; break
    except Exception: time.sleep(0.5)
if ok_srv: rec('setup','server_start','PASS','HTTP 200')
else: rec('setup','server_start','FAIL','server did not start on 5071'); save(); server.terminate(); sys.exit(1)
edge=r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
if not Path(edge).exists(): edge=r'C:\Program Files\Microsoft\Edge\Application\msedge.exe'
profile=FV/'edge_profile'
if profile.exists(): shutil.rmtree(profile,ignore_errors=True)
profile.mkdir(parents=True,exist_ok=True)
edge_proc=subprocess.Popen([edge,'--headless=new','--disable-gpu','--remote-debugging-port=9223',f'--user-data-dir={profile}','--no-first-run','--no-default-browser-check','about:blank'],stdout=open(FV/'edge.log','w'),stderr=subprocess.STDOUT)
time.sleep(3)
cdp=CDP(port=9223); cdp.connect(); cdp.send('Runtime.enable'); cdp.send('Page.enable')
def nav(url):
    cdp.send('Page.navigate',{'url':url})
    try: cdp.wait_event('Page.loadEventFired',timeout=15)
    except: time.sleep(2)
def eval_js(expr,timeout=30):
    r=cdp.send('Runtime.evaluate',{'expression':expr,'returnByValue':True,'awaitPromise':True},timeout=timeout)
    if 'exceptionDetails' in r.get('result',{}): raise RuntimeError(str(r['result']['exceptionDetails'])[:800])
    return r['result'].get('result',{}).get('value')
def screenshot(name):
    import base64; r=cdp.send('Page.captureScreenshot',{'format':'png'}); (FV/name).write_bytes(base64.b64decode(r['result']['data']))
nav('http://127.0.0.1:5071/'); time.sleep(1); screenshot('screenshot_home.png')
try:
    info=eval_js("(()=>{const g=document.getElementById('genderSelect');return {pid:!!document.getElementById('participantIdInput'),age:!!document.getElementById('ageInput'),opts:g?Array.from(g.options).map(o=>o.value):[],req:{p:document.getElementById('participantIdInput').required,a:document.getElementById('ageInput').required,g:document.getElementById('genderSelect').required}}})()")
    ok=info['pid'] and info['age'] and info['opts']==['','Male','Female'] and all(info['req'].values())
    rec('participant','fields_present','PASS' if ok else 'FAIL',info)
except Exception as e: rec('participant','fields_present','FAIL',str(e))
try:
    cal=eval_js("(()=>({hasCal:typeof showCalibration==='function',hasConfirm:typeof confirmCalibration==='function',hasSync:typeof syncCalibrationUI==='function',calTarget:CAL_TARGET_MM,hasPx:typeof pxPerMm!=='undefined'}))()")
    rec('calibration','ui_elements','PASS' if cal['hasCal'] and cal['hasConfirm'] and cal['calTarget']==50 else 'FAIL',cal)
except Exception as e: rec('calibration','ui_elements','FAIL',str(e))
try:
    eval_js("(()=>{document.getElementById('calibrationModal').classList.add('active');document.getElementById('calSlider').value=189;updateCalBar(189);saveCalibration();})()")
    time.sleep(1.3)
    st=eval_js("(()=>({pxPerMm,confirmed:calibrationConfirmed,cstored:localStorage.getItem('vs_calibration_confirmed'),confirm:document.getElementById('calConfirmState').textContent}))()")
    rec('calibration','save_resets_confirmation','PASS' if abs(st['pxPerMm']-3.78)<1e-9 and st['confirmed']==False and st['cstored']=='0' else 'FAIL',st)
    eval_js("confirmCalibration()")
    st2=eval_js("(()=>({confirmed:calibrationConfirmed,cstored:localStorage.getItem('vs_calibration_confirmed'),confirm:document.getElementById('calConfirmState').textContent}))()")
    rec('calibration','confirm_step','PASS' if st2['confirmed']==True and st2['cstored']=='1' and 'Confirmed' in st2['confirm'] else 'FAIL',st2)
    screenshot('screenshot_calibrated.png')
except Exception as e: rec('calibration','save_confirm_flow','FAIL',traceback.format_exc()[-400:])
try:
    geom=eval_js("(()=>({NEAR_MM,FAR_MM,CAL_TARGET_MM,nearLabel:getDistLabel('near'),farLabel:getDistLabel('far'),LETTERS_PER_SIZE}))()")
    exp={'NEAR_MM':[8,5,3,2,1.5],'FAR_MM':[16,10,6,4,3],'CAL_TARGET_MM':50,'nearLabel':'40 cm','farLabel':'80 cm','LETTERS_PER_SIZE':5}
    rec('geometry','constants_unchanged','PASS' if json.dumps(geom)==json.dumps(exp) else 'FAIL',{'actual':geom,'expected':exp})
except Exception as e: rec('geometry','constants_unchanged','FAIL',str(e))

def run_eye(eye, set_idx, correct_lt):
    eval_js(f"(()=>{{document.getElementById('eyeSelect').value='{eye}';currentEye='{eye}';updateEyeStatus();document.getElementById('setSelect').value='{set_idx}';}})()")
    eval_js("(()=>{if(!orderSelected){selectOrder(true);} if(!testRunning){startTest();}})()")
    for _ in range(3000):
        state=eval_js("(()=>({tr:testRunning,fd:firstDistDone,wr:waitingForResp,li:letterIndex,modal:document.getElementById('transitionModal')?document.getElementById('transitionModal').classList.contains('active'):false}))()")
        if state.get('modal'):
            eval_js("(()=>{if(typeof continueToSecondDistance==='function')continueToSecondDistance(); else if(typeof startSecondDistance==='function')startSecondDistance(); else document.getElementById('transitionModal').classList.remove('active');})()")
            time.sleep(0.1); continue
        if (not state['tr']) and state['fd']:
            return state
        if state['wr']:
            li=state['li']
            eval_js(f"respond({str(li < correct_lt).lower()})")
        time.sleep(0.02)
    return eval_js("(()=>({tr:testRunning,fd:firstDistDone,timeout:true}))()")

try:
    eval_js("(()=>{resetAll(); document.getElementById('participantIdInput').value='SYN001'; document.getElementById('ageInput').value='25'; document.getElementById('genderSelect').value='Male'; if(!(Number.isFinite(pxPerMm)&&pxPerMm>0)){pxPerMm=3.78; localStorage.setItem('vs_px_per_mm','3.78');} calibrationConfirmed=true; localStorage.setItem('vs_calibration_confirmed','1'); syncCalibrationUI();})()")
    st=run_eye('right','0',3)
    rec('workflow','synthetic_right_eye','PASS' if st.get('fd') and not st.get('tr') else 'FAIL',st)
except Exception as e: rec('workflow','synthetic_right_eye','FAIL',traceback.format_exc()[-500:])
try:
    st=run_eye('left','1',4)
    es=eval_js("(()=>({r:!!eyeSessions.right,l:!!eyeSessions.left}))()")
    ok=st.get('fd') and not st.get('tr') and es.get('r') and es.get('l')
    rec('workflow','synthetic_left_eye_bilateral','PASS' if ok else 'FAIL',{'state':st,'eyeSessions':es})
    screenshot('screenshot_bilateral.png')
except Exception as e: rec('workflow','synthetic_left_eye_bilateral','FAIL',traceback.format_exc()[-500:])
try:
    csv_text=eval_js("""(()=>new Promise(res=>{const orig=URL.createObjectURL; URL.createObjectURL=(blob)=>{blob.text().then(t=>{URL.createObjectURL=orig;res(t);}); return 'blob:test';}; downloadCSV(); setTimeout(()=>{URL.createObjectURL=orig;res('timeout');},3000);}))()""", timeout=30)
    lines=[l for l in csv_text.splitlines() if l.strip()]
    hdr=lines[0].split(',') if lines else []; vals=lines[1].split(',') if len(lines)>1 else []
    ok=('participant_id' in hdr and 'age' in hdr and 'gender' in hdr and 'SYN001' in vals and '25' in vals and 'Male' in vals)
    rec('csv','export_metadata','PASS' if ok else 'FAIL',{'hdr':hdr[:8],'vals':vals[:8]})
except Exception as e: rec('csv','export_metadata','FAIL',str(e))
try:
    eval_js("(()=>{document.getElementById('participantIdInput').value='';document.getElementById('ageInput').value='';document.getElementById('genderSelect').value='';})()")
    msg=eval_js("""(async()=>{try{await submitPrediction(); return document.getElementById('predictionError').textContent||'noerr';}catch(e){return String(e)}})()""", timeout=30)
    rec('validation','missing_fields','PASS' if any(k in str(msg).lower() for k in ['required','gender','age','participant']) else 'FAIL',msg)
except Exception as e: rec('validation','missing_fields','FAIL',str(e))
try:
    eval_js("(()=>{resetAll();})()")
    st=eval_js("(()=>({testRunning,firstDistDone,distOrder:distanceOrder.length,results:document.getElementById('results').classList.contains('show')}))()")
    ok=(st['testRunning']==False and st['firstDistDone']==False and st['distOrder']==0 and st['results']==False)
    rec('validation','reset_clears_test_state','PASS' if ok else 'FAIL',st)
except Exception as e: rec('validation','reset_clears_test_state','FAIL',str(e))
try:
    from staging_inference import StagingUV2Service
    import pandas as pd
    svc=StagingUV2Service(); svc.load()
    feat_df=pd.DataFrame([
        {'participant_id':'SYN001','eye':'right','near_min_font':1.5,'near_accuracy':0.9,'near_response_time':1200,'latency_slope':0.1,'far_min_font':4.0,'far_accuracy':0.8,'far_response_time':1300,'far_latency_slope':0.1,'age':25,'cs_factor':1.0,'A_max':1.0},
        {'participant_id':'SYN001','eye':'left','near_min_font':1.5,'near_accuracy':0.85,'near_response_time':1250,'latency_slope':0.1,'far_min_font':4.0,'far_accuracy':0.75,'far_response_time':1350,'far_latency_slope':0.1,'age':25,'cs_factor':1.0,'A_max':1.0},
    ])
    out=svc.predict(feat_df, backend='phaseD_uv2_h32')
    d0=out['results'][0]
    ok=out.get('model_backend')=='phaseD_uv2_h32' and set([e.get('eye') for e in out['results']])=={'right','left'}
    ok=ok and len(d0.get('model_details',{}).get('reg_models',[]))==5 and len(d0.get('model_details',{}).get('cls_models',[]))==5
    ok=ok and d0.get('classification',{}).get('cutoff_d')==-0.5
    rec('prediction','h32_bilateral_service','PASS' if ok else 'FAIL',{'backend':out.get('model_backend'),'reg':len(d0.get('model_details',{}).get('reg_models',[])),'cls':len(d0.get('model_details',{}).get('cls_models',[])),'cutoff':d0.get('classification',{}).get('cutoff_d')})
    (FV/'prediction_service_fixture.json').write_text(json.dumps({'synthetic_fixture':True,'note':'SYNTHETIC ONLY - NOT CLINICAL','output':out},indent=2,default=str),encoding='utf-8')
except Exception as e: rec('prediction','h32_bilateral_service','FAIL',traceback.format_exc()[-700:])
try:
    eval_js("(()=>{resetAll(); document.getElementById('participantIdInput').value='SYN001'; document.getElementById('ageInput').value='25'; document.getElementById('genderSelect').value='Male'; if(!(Number.isFinite(pxPerMm)&&pxPerMm>0)){pxPerMm=3.78; localStorage.setItem('vs_px_per_mm','3.78');} calibrationConfirmed=true; localStorage.setItem('vs_calibration_confirmed','1'); syncCalibrationUI();})()")
    run_eye('right','0',3); run_eye('left','1',4)
    resp=eval_js("""(async()=>{const payload=buildPredictionPayload(); if(!payload.eyes||Object.keys(payload.eyes).length<2) return {skip:'not_bilateral',eyes:Object.keys(payload.eyes||{})}; const r=await fetch('/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}); const d=await r.json().catch(()=>({})); return {status:r.status,ok:d.ok,hasRes:!!d.results,backend:d.model_backend,err:d.error,detail:d.detail};})()""", timeout=180)
    rec('prediction','browser_predict_endpoint','PASS' if resp.get('status')==200 and resp.get('ok') else 'FAIL',resp)
    resp2=eval_js("""(async()=>{const payload=buildPredictionPayload(); const r=await fetch('/predict',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}); return r.status;})()""", timeout=180)
    rec('validation','repeated_submission','PASS' if resp2==200 else 'FAIL',resp2)
except Exception as e: rec('prediction','browser_predict_endpoint','FAIL',traceback.format_exc()[-600:])
save()
try: cdp.close()
except: pass
try: edge_proc.terminate()
except: pass
try: server.terminate()
except: pass
print('SUMMARY',len(results),'PASS',sum(1 for r in results if r['status']=='PASS'),'FAIL',sum(1 for r in results if r['status']=='FAIL'))
