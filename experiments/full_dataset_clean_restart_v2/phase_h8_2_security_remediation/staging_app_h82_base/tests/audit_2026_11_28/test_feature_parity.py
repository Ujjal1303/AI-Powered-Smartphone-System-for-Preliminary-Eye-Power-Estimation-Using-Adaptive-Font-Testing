import json, sys
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'integrated_app'))
from app_feature_engineering import build_feature_df

proc=pd.read_csv(ROOT/'data/processed/eye_level_dataset.csv')
rows=[]
for i in range(min(30,len(proc))):
    r=proc.iloc[i]
    eye={}
    for pfx,sizes in [('near',[8,5,3,2,1.5]),('far',[16,10,6,4,3])]:
        for s in sizes:
            k=f"{pfx}_rt_{str(s).replace('.','pt')}mm"
            eye[k]=float(r[k]) if k in r and pd.notna(r[k]) else 1000.0
            ck=f"{pfx}_correct_{str(s).replace('.','pt')}mm"
            eye[ck]=5.0 if float(r.get(ck,0))>=1 else 0.0
            bk=f"{pfx}_blur_{str(s).replace('.','pt')}mm"
            if bk in r and pd.notna(r[bk]): eye[bk]=float(r[bk])
    feat_df=build_feature_df(str(r['participant_id']), {'right':eye}, float(r['age']))
    got=feat_df.iloc[0]
    age=float(r['age'])
    exp_A_max=max(0.0,25.0-0.4*age)
    exp_cs=max(0.60,1.0-0.006*max(0.0,age-20.0))
    checks={
        'near_min_font_mm': abs(float(r['near_min_font_mm'])-float(got['near_min_font']))<=1e-6,
        'far_min_font_mm': abs(float(r['far_min_font_mm'])-float(got['far_min_font']))<=1e-6,
        'near_response_time_ms': abs(float(r['near_response_time_ms'])-float(got['near_response_time']))<=1e-6,
        'far_response_time_ms': abs(float(r['far_response_time_ms'])-float(got['far_response_time']))<=1e-6,
        'A_max': abs(exp_A_max-float(got['A_max']))<=1e-6,
        'cs_factor': abs(exp_cs-float(got['cs_factor']))<=1e-6,
    }
    rows.append({'row':i,'ok':all(checks.values()),'checks':checks})
bad=[x for x in rows if not x['ok']]
print(json.dumps({'total':len(rows),'passed':len(rows)-len(bad),'failed':len(bad),'failures':bad[:10]}, indent=2))
sys.exit(0 if not bad else 1)
