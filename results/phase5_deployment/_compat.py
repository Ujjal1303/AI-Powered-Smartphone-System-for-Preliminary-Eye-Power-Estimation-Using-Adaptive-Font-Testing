import json, sys
from pathlib import Path
import pandas as pd
ROOT=Path.cwd(); P5=ROOT/'results/phase5_deployment'
sys.path.insert(0,str(ROOT/'src'))
from config import FEATURE_COLS
# feature schema compatibility
# App collects: near/far per size rt/correct/blur, age, gender, sphere_od/os (clinical, not for input), distance order etc.
# Frozen model expects FEATURE_COLS
app_fields={
 'near_min_font':'derivable from near per-size correct/rt/blur (min font size passed)',
 'near_accuracy':'derivable from near per-size correct',
 'near_response_time':'derivable from near per-size rt summary',
 'latency_slope':'derivable from near per-size RT vs font size',
 'far_min_font':'derivable',
 'far_accuracy':'derivable',
 'far_response_time':'derivable',
 'far_latency_slope':'derivable',
 'age':'direct input (present in form)',
 'cs_factor':'derived from age (config formula)',
 'A_max':'derived from age (config formula)'
}
rows=[]
for f in FEATURE_COLS:
    rows.append({'model_feature':f,'in_app_data_collection':app_fields.get(f,'unknown'),'status':'compatible_if_derived' if 'derivable' in app_fields.get(f,'') or 'derived' in app_fields.get(f,'') else 'direct','notes':app_fields.get(f,'')})
# UV1/UV2 also use participant_id, eye for grouping/fellow-eye
rows.append({'model_feature':'participant_id','in_app_data_collection':'present as participant_id','status':'required_for_grouping/fellow_eye','notes':'needed for UV1/UV2; not a predictive numeric feature'})
rows.append({'model_feature':'eye','in_app_data_collection':'implied by OD/OS measurements; app currently captures per-participant, not structured per-eye','status':'gap','notes':'App must collect/emit per-eye records (left/right) with own measurements'})
rows.append({'model_feature':'fellow-eye measurements','in_app_data_collection':'possible if both eyes tested','status':'conditional','notes':'UV2 uses fellow-eye lookup within same split-permitted df; deployment must provide both eyes when available, else NaN->train median behavior'})
pd.DataFrame(rows).to_excel(P5/'feature_schema_compatibility.xlsx',index=False)
print('ok')
