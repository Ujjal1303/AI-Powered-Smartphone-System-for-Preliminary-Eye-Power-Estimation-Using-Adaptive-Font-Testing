import json, warnings
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
ROOT=Path.cwd(); OUT=ROOT/'results/phase4_1_resolution'
import sys; sys.path.insert(0,str(ROOT/'src'))
import phase3_full_run1 as p3
from config import FEATURE_COLS

df=p3.load_eye_data().copy()
# identify exact feature+sphere duplicates
dup_mask=df.duplicated(subset=FEATURE_COLS+['sphere'], keep=False)
dup=df.loc[dup_mask].copy()
# group
groups=[]
for i,(k,g) in enumerate(dup.groupby(FEATURE_COLS+['sphere'], dropna=False)):
    groups.append({
        'group':i+1,'n_rows':len(g),'n_participants':g['participant_id'].nunique(),
        'participant_ids':';'.join(map(str,sorted(g['participant_id'].unique()))),
        'eyes':';'.join(sorted(g['eye'].unique())),
        'spheres':';'.join(map(str,sorted(g['sphere'].unique()))),
        'outer_folds':';'.join(map(str,sorted(g['outer_fold'].unique()))),
    })
gdf=pd.DataFrame(groups)

detail_rows=[]
for i,(k,g) in enumerate(dup.groupby(FEATURE_COLS+['sphere'], dropna=False)):
    for _,r in g.sort_values(['participant_id','eye']).iterrows():
        row={'dup_group':i+1,'participant_id':int(r['participant_id']),'eye':r['eye'],'outer_fold':int(r['outer_fold']),'sphere':float(r['sphere']),'y_cls_m050':int(r['y_cls'])}
        for c in FEATURE_COLS: row[c]=r[c]
        for c in ['source_file','group_folder','label','diagnosis','eye_file','eye_csv','file','path']:
            if c in r.index: row[c]=r[c]
        detail_rows.append(row)
ddf=pd.DataFrame(detail_rows)

# check raw CSV identity if paths available
raw_checks=[]
for _,r in ddf.iterrows():
    raw_checks.append({'participant_id':r['participant_id'],'eye':r['eye'],'dup_group':r['dup_group']})
# try to locate raw files by participant/eye in data
raw_dir=ROOT/'data/raw'
# search for participant files
pids=sorted(ddf['participant_id'].unique().tolist())
file_map=[]
for pid in pids:
    # look in common locations
    for pat in [f"**/*{pid}*left*.csv",f"**/*{pid}*right*.csv",f"**/*{pid}*.csv"]:
        for fp in raw_dir.glob(pat):
            file_map.append({'participant_id':pid,'matched_file':str(fp.relative_to(ROOT)).replace('\\','/'),'size':fp.stat().st_size})
fdf=pd.DataFrame(file_map).drop_duplicates() if file_map else pd.DataFrame(columns=['participant_id','matched_file','size'])

summary=pd.DataFrame([{
    'total_duplicate_rows':int(len(ddf)),
    'total_duplicate_groups':int(ddf['dup_group'].nunique()),
    'affected_participants':int(ddf['participant_id'].nunique()),
    'all_within_same_participant':bool(gdf['n_participants'].eq(1).all()),
    'all_left_right_pairs':bool(gdf['eyes'].eq('left;right').all()),
    'all_n_rows_2':bool(gdf['n_rows'].eq(2).all()),
    'participant_ids':';'.join(map(str,sorted(ddf['participant_id'].unique().tolist()))),
}])

with pd.ExcelWriter(OUT/'duplicate_measurement_investigation.xlsx') as w:
    summary.to_excel(w,'summary',index=False)
    gdf.to_excel(w,'duplicate_groups',index=False)
    ddf.to_excel(w,'duplicate_rows',index=False)
    fdf.to_excel(w,'raw_file_matches',index=False)
print(summary.to_dict('records')[0])
print('groups',len(gdf))
