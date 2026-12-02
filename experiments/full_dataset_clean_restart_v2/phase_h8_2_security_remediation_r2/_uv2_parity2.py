
import json, hashlib, sys
from pathlib import Path
import numpy as np, pandas as pd
base=Path(r"E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main")
r2=base/'experiments/full_dataset_clean_restart_v2/phase_h8_2_security_remediation_r2'
sys.path.insert(0,str(base/'integrated_app/models/source'))
sys.path.insert(0,str(base/'integrated_app'))
sys.path.insert(0,str(base/'experiments/full_dataset_clean_restart_v2/phase_h3_2_adapter_reimplementation'))
from model_adapters.phaseD_uv2_adapter_h3_2 import PhaseDUV2AdapterH32
ad=PhaseDUV2AdapterH32()
feat=ad.expected_features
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
par=[]
for fold in range(1,6):
    for task in ['regression','classification']:
        art=model_dir/f'fold{fold}_{"reg" if task=="regression" else "cls"}_UV2.joblib'
        ad2=PhaseDUV2AdapterH32()
        ad2.load_model({'artifact_path':str(art),'task':task,'sha256':hashlib.sha256(art.read_bytes()).hexdigest(),'feature_names':feat})
        try:
            outs=[]
            for _,row in df.iterrows():
                req={'features':{c:row[c] for c in feat}, 'participant_id':row['participant_id'],'eye':row['eye']}
                vr=ad2.validate_input(req)
                if not vr.ok:
                    outs.append({'error':str(vr.errors[0])[:120]}); continue
                fb=ad2.transform_features(req)
                if task=='regression':
                    o=ad2.predict_regression(fb); outs.append({'sphere':o.sphere_d_mean})
                else:
                    o=ad2.predict_classification(fb); outs.append({'p_myopia':o.p_myopia,'label':o.label_by_probability,'thr':o.threshold})
            par.append({'fold':fold,'task':task,'status':'PASS','n':len(outs),'sample':json.dumps(outs[0],default=str)[:200]})
        except Exception as e:
            par.append({'fold':fold,'task':task,'status':'FAIL','n':0,'error':str(e)[:300]})
pd.DataFrame(par).to_csv(r2/'uv2_synthetic_parity.csv',index=False)
print(pd.DataFrame(par)[['fold','task','status','n']].to_string(index=False))
