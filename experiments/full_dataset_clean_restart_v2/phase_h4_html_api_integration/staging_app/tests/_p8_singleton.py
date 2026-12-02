
import json,sys
from pathlib import Path
ROOT=Path.cwd(); sys.path.insert(0,str(ROOT/'integrated_app')); sys.path.insert(0,str(ROOT/'integrated_app/models/source'))
import model_loader
orig=model_loader.load_ensembles
calls={'n':0}
def wrapped(): calls['n']+=1; return orig()
model_loader.load_ensembles=wrapped
from app import app
with app.test_client() as c:
    for _ in range(5): c.get('/api/health')
    c.post('/api/predict', json={})
print(json.dumps({'load_calls':calls['n']}))
