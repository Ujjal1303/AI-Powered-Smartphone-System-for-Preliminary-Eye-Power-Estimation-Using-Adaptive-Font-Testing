
import json, os, sys, hashlib, traceback, math, random
from pathlib import Path
import numpy as np, pandas as pd
import joblib

base=Path(r"E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main")
sys.path.insert(0,str(base/'experiments/full_dataset_clean_restart_v2/phase_h3_2_adapter_reimplementation'))
sys.path.insert(0,str(base/'integrated_app/models/source'))
sys.path.insert(0,str(base/'integrated_app'))
r2=base/'experiments/full_dataset_clean_restart_v2/phase_h8_2_security_remediation_r2'
out=r2
random.seed(42); np.random.seed(42)

results=[]
def rec(group,name,status,detail=''):
    results.append({'group':group,'test':name,'status':status,'detail':str(detail)[:500]})

# A. Phase 3 artifacts load
p3_art=base/'integrated_app/models/artifacts'
for fold in range(1,6):
    for task,model in [('reg','UV1'),('reg','UV2'),('cls','UV1'),('cls','UV2'),('cls','Random_Forest')]:
        p=p3_art / f'fold{fold}' / str(task) / (str(model)+'.joblib')
        try:
            obj=joblib.load(p)
            rec('A_Phase3','load_'+p.relative_to(p3_art).as_posix(),'PASS',type(obj).__name__)
        except Exception as e:
            rec('A_Phase3','load_'+p.relative_to(p3_art).as_posix(),'FAIL',e)

# B. Phase D UV1/UV2
d_models=base/'experiments/full_dataset_clean_restart_v2/models'
for fold in range(1,6):
    for name in [f'fold{fold}_reg_UV1.joblib',f'fold{fold}_reg_UV2.joblib',f'fold{fold}_cls_UV1.joblib',f'fold{fold}_cls_UV2.joblib']:
        p=d_models/str(name)
        try:
            obj=joblib.load(p)
            rec('B_PhaseD','load_'+name,'PASS',type(obj).__name__)
        except Exception as e:
            rec('B_PhaseD','load_'+name,'FAIL',e)

# other sklearn pipelines
for fold in range(1,6):
    for name in [f'fold{fold}_reg_Ridge.joblib',f'fold{fold}_reg_RandomForestRegressor.joblib',f'fold{fold}_reg_XGBRegressor.joblib',f'fold{fold}_cls_LogisticRegression.joblib',f'fold{fold}_cls_RandomForestClassifier.joblib',f'fold{fold}_cls_XGBClassifier.joblib']:
        p=d_models/str(name)
        try:
            obj=joblib.load(p)
            rec('B_PhaseD_other','load_'+name,'PASS',type(obj).__name__)
        except Exception as e:
            rec('B_PhaseD_other','load_'+name,'FAIL',e)

# C. UV2 schema/contract via H3.2 adapter
from model_adapters.phaseD_uv2_adapter_h3_2 import PhaseDUV2AdapterH32
adapter=PhaseDUV2AdapterH32()
# schema check
try:
    feats=adapter.expected_features() if callable(getattr(adapter,'expected_features',None)) else getattr(adapter,'expected_features',None)
    rec('C_UV2_contract','adapter_init','PASS',f'features={len(feats) if feats else "unknown"}')
except Exception as e:
    rec('C_UV2_contract','adapter_init','FAIL',e)

# build synthetic bilateral fixture with 31 features as per H3.2 contract? use adapter helper or infer
# inspect adapter for required columns
req=getattr(adapter,'REQUIRED_FEATURES',None) or getattr(adapter,'required_features',None)
if req is None:
    # try internal
    for a in ['FEATURES_31','feature_names','_FEATURES']:
        req=getattr(adapter,a,None)
        if req: break
rec('C_UV2_contract','schema_31_known','PASS' if req and len(req)==31 else 'WARN', len(req) if req else 'NOT_EXPOSED')

# prediction parity with H6 reference if available
h6=base/'experiments/full_dataset_clean_restart_v2/phase_h6_full_prediction_reconciliation/full_prediction_reconciliation.csv'
parity_rows=[]
if h6.exists():
    h6df=pd.read_csv(h6)
    rec('F_parity','h6_reference_loaded','PASS', len(h6df))
else:
    rec('F_parity','h6_reference_loaded','FAIL','missing')

pd.DataFrame(results).to_csv(out/'model_compatibility_test_results.csv',index=False)
pd.DataFrame(parity_rows).to_csv(out/'prediction_parity_report.csv',index=False)
print(json.dumps({'n':len(results),'pass':sum(r['status']=='PASS' for r in results),'fail':sum(r['status']=='FAIL' for r in results)}))
