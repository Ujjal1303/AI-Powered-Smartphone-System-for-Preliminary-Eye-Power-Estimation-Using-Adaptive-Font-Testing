import pandas as pd, numpy as np, json, sys
from pathlib import Path
ROOT=Path.cwd(); sys.path.insert(0,str(ROOT/'src'))
import phase3_full_run1 as p3
from config import FEATURE_COLS
df=p3.load_eye_data()
dup=df[df.duplicated(subset=FEATURE_COLS+['sphere'], keep=False)].copy()
# are duplicates within same participant or across?
rows=[]
for k,g in dup.groupby(FEATURE_COLS+['sphere']):
    rows.append({'n':len(g),'participants':g.participant_id.nunique(),'pids':sorted(g.participant_id.unique().tolist()),'eyes':sorted(g.eye.unique().tolist())})
r=pd.DataFrame(rows)
print(r['participants'].value_counts().to_dict())
print(r['n'].value_counts().to_dict())
print(r.head(10).to_string())
