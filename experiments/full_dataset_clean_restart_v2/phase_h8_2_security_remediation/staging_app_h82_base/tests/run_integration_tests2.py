# test without flask by calling service directly and simulating validation
import json, sys, traceback
from pathlib import Path
import numpy as np, pandas as pd
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT/'integrated_app'))
sys.path.insert(0,str(ROOT/'integrated_app/models/source'))
from validation import validate_payload, ValidationError
from app_feature_engineering import build_feature_df
from inference_service import InferenceService
from config import FEATURE_COLS

report=[]
def rec(name, status, detail):
    report.append({'test':name,'status':status,'detail':detail})
    print(name,status)

real_df=pd.read_csv(ROOT/'data/processed/eye_level_dataset.csv')
pid=real_df.groupby('participant_id').size(); pid=int(pid[pid==2].index[0])
g=real_df[real_df.participant_id==pid].copy()
age=float(g['age'].iloc[0])
def row_to_eye(r):
    e={}
    for col in r.index:
        if col.startswith(('near_rt_','near_correct_','near_blur_','far_rt_','far_correct_','far_blur_')):
            e[col]=float(r[col]) if pd.notna(r[col]) else None
    return e
eyes={r['eye']:row_to_eye(r) for _,r in g.iterrows()}
payload={'participant_id':str(pid),'age':age,'eyes':eyes}

svc=InferenceService()
# health
try:
    h=svc.health(); rec('health', 'PASS' if h['status']=='ok' else 'FAIL', {'models':list(h['models'].keys())})
except Exception as e:
    rec('health','FAIL',str(e))

# both eyes
try:
    clean=validate_payload(payload)
    feat=build_feature_df(clean['participant_id'],clean['eyes'],clean['age'], correct_format=clean.get('correct_format'))
    out=svc.predict(feat)
    ok=out['n_eyes']==2 and len(out['results'])==2
    rec('both_eye_prediction','PASS' if ok else 'FAIL',{'n_eyes':out['n_eyes'],'eyes':[r['eye'] for r in out['results']]})
except Exception as e:
    rec('both_eye_prediction','FAIL',traceback.format_exc()[-500:])

# right only
try:
    p_r={'participant_id':payload['participant_id'],'age':age,'eyes':{'right':eyes['right']},'correct_format':payload.get('correct_format','binary_pass_flags_0_1')}
    clean=validate_payload(p_r); feat=build_feature_df(clean['participant_id'],clean['eyes'],clean['age'], correct_format=clean.get('correct_format'))
    out=svc.predict(feat)
    rec('right_eye_only','PASS' if out['n_eyes']==1 else 'FAIL',{'warnings':out['warnings']})
except Exception as e:
    rec('right_eye_only','FAIL',traceback.format_exc()[-400:])

# left only
try:
    p_l={'participant_id':payload['participant_id'],'age':age,'eyes':{'left':eyes['left']},'correct_format':payload.get('correct_format','binary_pass_flags_0_1')}
    clean=validate_payload(p_l); feat=build_feature_df(clean['participant_id'],clean['eyes'],clean['age'], correct_format=clean.get('correct_format'))
    out=svc.predict(feat)
    rec('left_eye_only','PASS' if out['n_eyes']==1 else 'FAIL',{'warnings':out['warnings']})
except Exception as e:
    rec('left_eye_only','FAIL',traceback.format_exc()[-400:])

# missing raw feature
try:
    p_bad=json.loads(json.dumps(payload)); del p_bad['eyes']['right']['near_rt_8mm']
    validate_payload(p_bad); rec('missing_raw_feature','FAIL','should have raised')
except ValidationError as e:
    rec('missing_raw_feature','PASS',str(e))
except Exception as e:
    rec('missing_raw_feature','FAIL',str(e))

# invalid input
try:
    p_inv=json.loads(json.dumps(payload)); p_inv['age']=-1
    validate_payload(p_inv); rec('invalid_input_age','FAIL','should have raised')
except ValidationError as e:
    rec('invalid_input_age','PASS',str(e))
except Exception as e:
    rec('invalid_input_age','FAIL',str(e))

# repeatability
try:
    clean=validate_payload(payload); feat=build_feature_df(clean['participant_id'],clean['eyes'],clean['age'], correct_format=clean.get('correct_format'))
    o1=svc.predict(feat); o2=svc.predict(feat)
    same=json.dumps(o1['results'],sort_keys=True)==json.dumps(o2['results'],sort_keys=True)
    rec('repeatability','PASS' if same else 'FAIL',{'same':same})
except Exception as e:
    rec('repeatability','FAIL',str(e))

# fresh reload
try:
    svc2=InferenceService()
    clean=validate_payload(payload); feat=build_feature_df(clean['participant_id'],clean['eyes'],clean['age'], correct_format=clean.get('correct_format'))
    o1=svc.predict(feat); o2=svc2.predict(feat)
    same=json.dumps(o1['results'],sort_keys=True)==json.dumps(o2['results'],sort_keys=True)
    rec('fresh_artifact_reload','PASS' if same else 'FAIL',{'same':same})
except Exception as e:
    rec('fresh_artifact_reload','FAIL',traceback.format_exc()[-400:])

# heterogeneity disclosed
try:
    clean=validate_payload(payload); feat=build_feature_df(clean['participant_id'],clean['eyes'],clean['age'], correct_format=clean.get('correct_format'))
    out=svc.predict(feat)
    has=any(r['regression']['config_heterogeneity_disclosed'] for r in out['results'])
    rec('uv2_heterogeneity_disclosed','PASS' if has else 'FAIL',{'disclosed':has})
except Exception as e:
    rec('uv2_heterogeneity_disclosed','FAIL',str(e))

# fellow warning
try:
    p_r={'participant_id':payload['participant_id'],'age':age,'eyes':{'right':eyes['right']},'correct_format':payload.get('correct_format','binary_pass_flags_0_1')}
    clean=validate_payload(p_r); feat=build_feature_df(clean['participant_id'],clean['eyes'],clean['age'], correct_format=clean.get('correct_format'))
    out=svc.predict(feat)
    rec('single_eye_fellow_warning','PASS' if any('Single-eye' in w for w in out['warnings']) else 'FAIL',out['warnings'])
except Exception as e:
    rec('single_eye_fellow_warning','FAIL',str(e))

Path(ROOT/'integrated_app/tests/integration_report.json').write_text(json.dumps(report,indent=2,default=str),encoding='utf-8')
print('SUMMARY',sum(1 for r in report if r['status']=='PASS'),'/',len(report))
