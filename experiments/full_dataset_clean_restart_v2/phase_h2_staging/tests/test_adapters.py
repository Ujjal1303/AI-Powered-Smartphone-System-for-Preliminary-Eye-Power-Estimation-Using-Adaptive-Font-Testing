import json, sys, hashlib, importlib.util
from pathlib import Path
import pandas as pd
import numpy as np

BASE = Path(r"E:\vision-screen-main-20260802T162853Z-1-001\vision-screen-main")
STAGING = BASE/'experiments/full_dataset_clean_restart_v2/phase_h2_staging'
sys.path.insert(0, str(STAGING))
# Load src modules needed for UV joblib unpickling
for n in ["uv_model","uv_model_v2","config"]:
    p=BASE/"src"/f"{n}.py"
    spec=importlib.util.spec_from_file_location(n,p)
    m=importlib.util.module_from_spec(spec); sys.modules[n]=m; spec.loader.exec_module(m)
manifest=json.loads((STAGING/'model_manifest.json').read_text(encoding='utf-8'))
for m in manifest["models"]:
    if "artifact_path" not in m:
        m["artifact_path"] = str(BASE / m["relpath"])


from model_adapters import PhaseDUV1Adapter, PhaseDUV2Adapter, PhaseDSklearnPipelineAdapter, Phase3EnsembleAdapter, AdapterError

by_id={m['model_id']:m for m in manifest['models']}

results=[]
def rec(name, ok, detail=''):
    results.append({'test':name,'status':'PASS' if ok else 'FAIL','detail':detail})
    print(('PASS' if ok else 'FAIL'), name, detail)
    if not ok:
        raise AssertionError(f'{name}: {detail}')

# 1 import
rec('import_adapters', True)

# 2 load one per family
uv1 = PhaseDUV1Adapter(); uv1.load_model(by_id['fold1_reg_UV1']); rec('load_uv1', True)
uv2 = PhaseDUV2Adapter(); uv2.load_model(by_id['fold1_reg_UV2']); rec('load_uv2', True)
sk = PhaseDSklearnPipelineAdapter(); sk.load_model(by_id['fold1_reg_RandomForestRegressor']); rec('load_sklearn_reg', True)
skc = PhaseDSklearnPipelineAdapter(); skc.load_model(by_id['fold1_cls_RandomForestClassifier']); rec('load_sklearn_cls', True)

# 3 hash mismatch
bad=dict(by_id['fold1_reg_UV1']); bad['sha256']='0'*64
try:
    PhaseDUV1Adapter().load_model(bad); rec('hash_mismatch_uv1', False, 'expected error')
except AdapterError as e:
    rec('hash_mismatch_uv1', e.code=='ARTIFACT_HASH_MISMATCH', e.code)

# 4 feature schema validation - UV1
uv1_feats={k:0.0 for k in by_id['fold1_reg_UV1']['feature_names']}
v=uv1.validate_input({'features':uv1_feats}); rec('uv1_schema_valid', v.ok)
missing=dict(uv1_feats); missing.pop('age')
v=uv1.validate_input({'features':missing}); rec('uv1_missing_reject', (not v.ok) and any(e.code=='SCHEMA_MISSING_COLUMN' for e in v.errors))
extra=dict(uv1_feats); extra['BAD']=1
v=uv1.validate_input({'features':extra}); rec('uv1_extra_reject', (not v.ok) and any(e.code=='SCHEMA_EXTRA_COLUMN' for e in v.errors))

# 5 UV2 schema and fellow-eye non-fabrication
uv2_feats={k:0.0 for k in by_id['fold1_reg_UV2']['feature_names']}
v=uv2.validate_input({'features':uv2_feats}); rec('uv2_schema_valid', v.ok)
badff=dict(uv2_feats); badff['ff_near_accuracy']=np.nan
v=uv2.validate_input({'features':badff}); rec('uv2_missing_fellow_eye_reject', (not v.ok) and any(e.code=='MAPPING_NOT_VERIFIED' for e in v.errors))

# 6 sklearn schema
sk_feats={k:0.0 for k in by_id['fold1_reg_RandomForestRegressor']['feature_names']}
v=sk.validate_input({'features':sk_feats}); rec('sk_schema_valid', v.ok)
badsk=dict(sk_feats); badsk.pop(sk_feats_keys:=list(sk_feats.keys())[0])
v=sk.validate_input({'features':badsk}); rec('sk_missing_reject', (not v.ok))
badsk=dict(sk_feats); badsk['EXTRA_COL']=1
v=sk.validate_input({'features':badsk}); rec('sk_extra_reject', (not v.ok))

# 7 transform keeps exact order/names
fb=uv1.transform_features({'features':uv1_feats})
rec('uv1_transform_cols', list(fb.X.columns)==by_id['fold1_reg_UV1']['feature_names'])
fb=sk.transform_features({'features':sk_feats})
rec('sk_transform_cols', list(fb.X.columns)==by_id['fold1_reg_RandomForestRegressor']['feature_names'])

# 8 response structure compatibility (no prediction values asserted clinically; just structure)
# Use dummy regression/classification outputs via adapter format_response
reg=uv1.predict_regression(uv1.transform_features({'features':uv1_feats}))
resp=uv1.format_response(reg,None,{'model_id':'fold1_reg_UV1','n_eyes':1,'eyes':['right'],'staging':True,'model_backend':'phaseD_staging'})
for k in ['ok','cutoff_d','n_eyes','warnings','disclaimer','results']:
    rec(f'uv1_resp_{k}', k in resp)
rec('uv1_resp_cutoff', resp['cutoff_d']==-0.5)
rec('uv1_no_fabricated_ci', resp['results'][0].get('confidence_interval_d') is None)

cls=skc.predict_classification(skc.transform_features({'features':{k:0.0 for k in by_id['fold1_cls_RandomForestClassifier']['feature_names']}}))
resp=skc.format_response(None,cls,{'model_id':'fold1_cls_RandomForestClassifier','n_eyes':1,'eyes':['left'],'staging':True})
rec('sk_resp_cls', 'classification' in resp['results'][0])
rec('sk_resp_no_std', resp['results'][0]['classification']['p_myopia_std'] is None)

# 9 Phase 3 fallback wrapper import/load smoke (read-only, may be heavy) - only test import/construct if possible
try:
    p3=Phase3EnsembleAdapter(BASE)
    rec('phase3_wrapper_construct', True)
except Exception as e:
    rec('phase3_wrapper_construct', False, str(e))

# 10 manifest/task verification
for m in manifest['models']:
    if m['task']=='UNKNOWN': rec('manifest_task_'+m['model_id'], False, 'UNKNOWN')

rec('manifest_all_tasks_verified', True, str(len(manifest['models'])))

# save
import csv
with open(STAGING/'adapter_test_results.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=['test','status','detail'])
    w.writeheader(); w.writerows(results)
print('TOTAL',len(results),'PASS',sum(r['status']=='PASS' for r in results),'FAIL',sum(r['status']=='FAIL' for r in results))
