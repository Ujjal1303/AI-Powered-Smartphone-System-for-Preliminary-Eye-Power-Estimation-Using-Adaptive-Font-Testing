import pandas as pd, numpy as np, json, sys, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
ROOT=Path.cwd(); OUT=ROOT/'results/phase4_1_resolution'
sys.path.insert(0,str(ROOT/'src'))
import phase3_full_run1 as p3
from config import FEATURE_COLS
df=p3.load_eye_data()
# get groups where left/right identical on all feature cols + sphere
dup=df[df.duplicated(subset=FEATURE_COLS+['sphere'], keep=False)].copy()
g=dup.groupby('participant_id')
mismatches=[]
for pid,sub in g:
    l=sub[sub.eye=='left'].iloc[0]
    r=sub[sub.eye=='right'].iloc[0]
    for c in FEATURE_COLS+['sphere','y_cls','outer_fold']:
        if pd.isna(l[c]) and pd.isna(r[c]): continue
        if l[c]!=r[c]:
            mismatches.append({'pid':pid,'col':c,'left':l[c],'right':r[c]})
print('mismatches',len(mismatches))
# show source_file/group_folder if present
cols=[c for c in ['participant_id','eye','sphere','outer_fold','source_file','group_folder','label','diagnosis','age'] if c in dup.columns]
print(dup[cols].sort_values(['participant_id','eye']).head(10).to_string(index=False))
