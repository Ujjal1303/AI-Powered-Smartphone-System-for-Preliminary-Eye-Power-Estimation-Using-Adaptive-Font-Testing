# singleton load-once test with waitress entry (via app.get_service instrumentation)
import json, subprocess, sys
from pathlib import Path
ROOT=Path.cwd(); py=str(ROOT/'.venv/Scripts/python.exe')
code=r'''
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
'''
Path(ROOT/'integrated_app/tests/_p8_singleton.py').write_text(code,encoding='utf-8')
p=subprocess.run([py,'integrated_app/tests/_p8_singleton.py'],cwd=str(ROOT),capture_output=True,text=True,timeout=900)
print(p.stdout.strip().splitlines()[-1] if p.stdout.strip() else p.stderr[-300:])
