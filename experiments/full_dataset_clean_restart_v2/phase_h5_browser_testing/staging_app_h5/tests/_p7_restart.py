# restart behavior: run two separate python processes invoking test client once each
import json, subprocess, sys
from pathlib import Path
ROOT=Path.cwd(); py=str(ROOT/'.venv/Scripts/python.exe')
code=r'''
import json,sys
from pathlib import Path
ROOT=Path.cwd(); sys.path.insert(0,str(ROOT/'integrated_app')); sys.path.insert(0,str(ROOT/'integrated_app/models/source'))
import pandas as pd
from app import app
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
with app.test_client() as c:
    h=c.get('/api/health').get_json()
    p=c.post('/api/predict',json=payload).get_json()
    print(json.dumps({'health':h.get('ok'),'pred':p.get('ok'),'n':p.get('n_eyes'),'sphere':p['results'][0]['sphere_d_mean']}))
'''
Path(ROOT/'integrated_app/tests/_p7_restart_child.py').write_text(code,encoding='utf-8')
outs=[]
for i in range(2):
    p=subprocess.run([py,'integrated_app/tests/_p7_restart_child.py'],cwd=str(ROOT),capture_output=True,text=True,timeout=900)
    outs.append({'run':i+1,'rc':p.returncode,'out':p.stdout.strip().splitlines()[-1] if p.stdout.strip() else '', 'err':p.stderr.strip().splitlines()[-1] if p.stderr.strip() else ''})
print(json.dumps(outs,indent=2))
