
import json, hashlib, sys, warnings
from pathlib import Path
import numpy as np, pandas as pd, joblib
warnings.filterwarnings("ignore")
base=Path(r"E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main")
sys.path.insert(0,str(base/'integrated_app/models/source'))
sys.path.insert(0,str(base/'integrated_app'))
sys.path.insert(0,str(base/'experiments/full_dataset_clean_restart_v2/phase_h3_2_adapter_reimplementation'))
from model_adapters.phaseD_uv2_adapter_h3_2 import PhaseDUV2AdapterH32
# UV2 synthetic
ad=PhaseDUV2AdapterH32(); feat=ad.expected_features
rng=np.random.default_rng(42)
rows=[]
for i in range(6):
    r={c:float(rng.normal(0,1)) for c in feat}
    r['participant_id']=f'P{i//2+1}'; r['eye']='OD' if i%2==0 else 'OS'
    for c in feat:
        if 'correct' in c.lower(): r[c]=float(rng.uniform(0,1))
        if 'rt' in c.lower() and 'slope' not in c.lower(): r[c]=float(rng.uniform(200,1200))
    rows.append(r)
df=pd.DataFrame(rows)
model_dir=base/'experiments/full_dataset_clean_restart_v2/models'
out=[]
for fold in range(1,6):
    for task in ['regression','classification']:
        art=model_dir/f'fold{fold}_{"reg" if task=="regression" else "cls"}_UV2.joblib'
        ad2=PhaseDUV2AdapterH32()
        ad2.load_model({'artifact_path':str(art),'task':task,'sha256':hashlib.sha256(art.read_bytes()).hexdigest(),'feature_names':feat})
        for idx,row in df.iterrows():
            req={'features':{c:row[c] for c in feat}, 'participant_id':row['participant_id'],'eye':row['eye']}
            vr=ad2.validate_input(req)
            if not vr.ok: 
                out.append({'model':'UV2','fold':fold,'task':task,'idx':int(idx),'status':'INVALID'}); continue
            fb=ad2.transform_features(req)
            if task=='regression':
                o=ad2.predict_regression(fb); out.append({'model':'UV2','fold':fold,'task':task,'idx':int(idx),'status':'OK','value':o.sphere_d_mean})
            else:
                o=ad2.predict_classification(fb); out.append({'model':'UV2','fold':fold,'task':task,'idx':int(idx),'status':'OK','value':o.p_myopia,'label':o.label_by_probability})

# Phase 3 UV1/UV2/RF via integrated inference service
try:
    from inference_service import InferenceService
    svc=InferenceService()
    # build synthetic 31-feature input matching service expectation
    eyes={}
    for side in ['right','left']:
        e={}
        for s in ['8mm','5mm','3mm','2mm','1pt5mm']:
            e[f'near_rt_{s}']=1500.0; e[f'near_correct_{s}']=4; e[f'near_blur_{s}']=0
        for s in ['16mm','10mm','6mm','4mm','3mm']:
            e[f'far_rt_{s}']=1400.0; e[f'far_correct_{s}']=4; e[f'far_blur_{s}']=0
        eyes[side]=e
    from app_feature_engineering import build_feature_df
    feat_df=build_feature_df('SYNTH',eyes,25,correct_format='letter_counts_0_5',schema_version='v2_letter_counts')
    pred=svc.predict(feat_df)
    out.append({'model':'Phase3_service','fold':0,'task':'service','idx':0,'status':'OK','value':json.dumps(pred.get('results',[{}])[0].get('sphere_d_mean'),default=str)[:100]})
except Exception as e:
    out.append({'model':'Phase3_service','fold':0,'task':'service','idx':0,'status':'FAIL','error':str(e)[:200]})

import pandas as pd
pd.DataFrame(out).to_csv(r"E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main\experiments\full_dataset_clean_restart_v2\phase_h8_2_security_remediation_r2\_parity_orig.csv",index=False)
print(len(out))
