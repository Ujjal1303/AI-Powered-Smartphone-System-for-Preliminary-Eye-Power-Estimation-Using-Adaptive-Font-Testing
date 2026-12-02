# verify load-once behavior via health + logs in single process
import json, time, subprocess, os, requests, re
from pathlib import Path
ROOT=Path.cwd(); base='http://127.0.0.1:5000'; py=str(ROOT/'.venv/Scripts/python.exe')
env=os.environ.copy(); env['PYTHONUNBUFFERED']='1'
# Start server and monitor: instrument by calling health multiple times and checking process memory? Easier: count joblib load in model_loader by temp patch? No - do not modify artifacts; can modify test instrumentation file in tests.
# Instead, check app.py behavior: service is global singleton.
script=r'''
import sys, os
from pathlib import Path
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT/'integrated_app'))
sys.path.insert(0,str(ROOT/'integrated_app/models/source'))
import model_loader
orig=model_loader.load_ensembles
calls={'n':0}
def wrapped():
    calls['n']+=1
    return orig()
model_loader.load_ensembles=wrapped
from app import app, get_service
with app.test_client() as c:
    for i in range(3):
        r=c.get('/api/health')
        print(i, r.status_code, r.get_json().get('ok'))
    print('LOAD_CALLS',calls['n'])
    r=c.post('/api/predict', json={"bad":1})
    print('bad', r.status_code)
'''
Path(ROOT/'integrated_app/tests/_p7_singleton.py').write_text(script,encoding='utf-8')
p=subprocess.run([py,'integrated_app/tests/_p7_singleton.py'],cwd=str(ROOT),capture_output=True,text=True,timeout=600)
print(p.stdout[-500:])
print(p.stderr[-500:])
