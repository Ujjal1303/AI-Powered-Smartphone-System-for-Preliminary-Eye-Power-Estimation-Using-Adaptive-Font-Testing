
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
