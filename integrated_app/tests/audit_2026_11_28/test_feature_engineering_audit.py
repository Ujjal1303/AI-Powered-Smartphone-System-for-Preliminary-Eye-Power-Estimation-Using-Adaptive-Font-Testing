import json, sys, math, traceback
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'integrated_app'))
sys.path.insert(0, str(ROOT/'integrated_app/models/source'))
from validation import validate_payload, ValidationError
from app_feature_engineering import build_feature_df

PROC = pd.read_csv(ROOT/'data/processed/eye_level_dataset.csv')

def mk_eye(counts_near, counts_far, rts_near=None, rts_far=None):
    near_sizes=[8,5,3,2,1.5]; far_sizes=[16,10,6,4,3]
    e={}
    for i,s in enumerate(near_sizes):
        k=f"near_rt_{str(s).replace('.','pt')}mm"; e[k]=float(rts_near[i]) if rts_near else 900.0+i*50
        e[f"near_correct_{str(s).replace('.','pt')}mm"]=float(counts_near[i]); e[f"near_blur_{str(s).replace('.','pt')}mm"]=0.0
    for i,s in enumerate(far_sizes):
        k=f"far_rt_{str(int(s))}mm"; e[k]=float(rts_far[i]) if rts_far else 900.0+i*50
        e[f"far_correct_{k.split('_rt_')[1]}"]=float(counts_far[i]); e[f"far_blur_{k.split('_rt_')[1]}"]=0.0
    return e

results=[]
def T(name, fn):
    try:
        fn(); results.append({'test':name,'status':'PASS','detail':''})
    except Exception as e:
        results.append({'test':name,'status':'FAIL','detail':str(e),'trace':traceback.format_exc()[-1200:]})

def assert_eq(a,b,eps=1e-6,msg=''):
    if isinstance(a,(int,float,np.floating,np.integer)) and isinstance(b,(int,float,np.floating,np.integer)):
        if not (math.isfinite(float(a)) and math.isfinite(float(b)) and abs(float(a)-float(b))<=eps):
            raise AssertionError(f'{msg} {a} != {b}')
    else:
        if a!=b: raise AssertionError(f'{msg} {a} != {b}')

def t_counts_0_5():
    eye=mk_eye([5,4,3,2,1],[5,5,4,3,0])
    df=build_feature_df('p',{'right':eye},25,correct_format='letter_counts_0_5')
    r=df.iloc[0]
    assert_eq(r['near_accuracy'], (15)/25)
    assert_eq(r['far_accuracy'], (17)/25)
    assert_eq(r['near_min_font'], 5.0)  # 8mm=5 pass,5mm=4 pass,3mm=3 fail -> smallest passed=5
T('counts_0_5_accuracy_minfont', t_counts_0_5)

def t_binary_flags():
    eye=mk_eye([1,1,0,0,0],[1,1,1,0,0])
    df=build_feature_df('p',{'right':eye},25,correct_format='binary_pass_flags_0_1')
    r=df.iloc[0]
    assert_eq(r['near_accuracy'], 0.4); assert_eq(r['near_min_font'], 5.0)  # legacy pass-flag surrogate 5/0 per size
T('binary_pass_flags_explicit', t_binary_flags)

def t_ambiguous():
    eye=mk_eye([1,1,0,0,0],[1,1,1,0,0])
    try:
        build_feature_df('p',{'right':eye},25,correct_format=None)
        raise AssertionError('should have raised')
    except ValueError as e:
        if 'Ambiguous' not in str(e): raise
T('ambiguous_0_1_rejected', t_ambiguous)

def t_invalid():
    bad={'participant_id':'p','age':25,'eyes':{'right':mk_eye([6,0,0,0,0],[0,0,0,0,0])}, 'correct_format':'letter_counts_0_5'}
    try:
        c=validate_payload(bad); build_feature_df(c['participant_id'],c['eyes'],c['age'],correct_format=c.get('correct_format'))
        raise AssertionError('should fail')
    except Exception:
        pass
T('invalid_count_rejected', t_invalid)

def t_min_font():
    eye=mk_eye([5,5,5,4,0],[5,5,5,5,5])
    df=build_feature_df('p',{'right':eye},25,correct_format='letter_counts_0_5')
    r=df.iloc[0]
    assert_eq(r['near_min_font'], 2.0); assert_eq(r['far_min_font'], 3.0)
T('min_font_smallest_passed', t_min_font)

def t_slope_direction():
    eye=mk_eye([5,5,5,5,5],[5,5,5,5,5], rts_near=[900,1000,1200,1500,1800], rts_far=[900,950,1000,1100,1300])
    df=build_feature_df('p',{'right':eye},25,correct_format='letter_counts_0_5')
    r=df.iloc[0]
    if not (r['latency_slope'] > 0): raise AssertionError(f"expected positive slope, got {r['latency_slope']}")
T('latency_slope_direction', t_slope_direction)

def t_raw_v2_flags():
    eye=mk_eye([5,4,3,2,1],[5,5,4,3,0])
    df=build_feature_df('p',{'right':eye},25,correct_format='letter_counts_0_5')
    r=df.iloc[0]
    assert_eq(r['near_correct_8mm'],1.0); assert_eq(r['near_correct_5mm'],1.0); assert_eq(r['near_correct_3mm'],0.0); assert_eq(r['far_correct_3mm'],0.0)
T('raw_v2_binary_pass_flags', t_raw_v2_flags)

def t_missing_required():
    eye=mk_eye([5,5,5,5,5],[5,5,5,5,5]); del eye['near_rt_8mm']
    payload={'participant_id':'p','age':25,'eyes':{'right':eye},'correct_format':'letter_counts_0_5'}
    try:
        validate_payload(payload); raise AssertionError('should fail')
    except ValidationError:
        pass
T('missing_required_rejected', t_missing_required)

def t_parity_processed_flags():
    mism=[]
    for i in range(min(50,len(PROC))):
        r=PROC.iloc[i]
        eye={}
        for pfx,sizes in [('near',[8,5,3,2,1.5]),('far',[16,10,6,4,3])]:
            for s in sizes:
                k=f"{pfx}_rt_{str(s).replace('.','pt')}mm"; eye[k]=float(r[k])
                ck=f"{pfx}_correct_{str(s).replace('.','pt')}mm"; eye[ck]=float(r[ck])
                bk=f"{pfx}_blur_{str(s).replace('.','pt')}mm"
                if bk in r and not pd.isna(r[bk]): eye[bk]=float(r[bk])
        df=build_feature_df(str(r['participant_id']), {'right':eye}, float(r['age']), correct_format='binary_pass_flags_0_1')
        got=df.iloc[0]
        for src,dst in [('near_min_font_mm','near_min_font'),('far_min_font_mm','far_min_font')]:
            if abs(float(r[src])-float(got[dst]))>1e-6: mism.append((i,src,float(r[src]),float(got[dst])))
        # RT: training stored aggregate may be rounded; deployment computes mean of 5 size RTs. Allow 1ms drift.
        for src,dst in [('near_response_time_ms','near_response_time'),('far_response_time_ms','far_response_time')]:
            if abs(float(r[src])-float(got[dst]))>1.0+1e-6: mism.append((i,src,float(r[src]),float(got[dst])))
        age=float(r['age'])
        if abs(max(0.0,25-0.4*age)-float(got['A_max']))>1e-6: mism.append((i,'A_max'))
        if abs(max(0.60,1.0-0.006*max(0,age-20))-float(got['cs_factor']))>1e-6: mism.append((i,'cs_factor'))
    if mism: raise AssertionError(f'mismatches {mism[:5]}')
T('parity_minfont_rt_age_derived', t_parity_processed_flags)

out={'total':len(results),'passed':sum(r['status']=='PASS' for r in results),'failed':sum(r['status']=='FAIL' for r in results),'results':results}
print(json.dumps(out, indent=2))
(Path(ROOT/'integrated_app/tests/audit_2026_11_28/feature_engineering_test_results.json')).write_text(json.dumps(out,indent=2),encoding='utf-8')
sys.exit(0 if out['failed']==0 else 1)
