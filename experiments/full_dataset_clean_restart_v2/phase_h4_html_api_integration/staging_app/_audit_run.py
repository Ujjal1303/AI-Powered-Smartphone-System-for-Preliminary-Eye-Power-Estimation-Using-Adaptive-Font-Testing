import json, sys, traceback, subprocess, time, os, signal
from pathlib import Path
import numpy as np, pandas as pd
ROOT=Path('.').resolve()
sys.path.insert(0,str(ROOT/'integrated_app'))
sys.path.insert(0,str(ROOT/'integrated_app/models/source'))
from app_feature_engineering import build_feature_df
from validation import validate_payload
from inference_service import InferenceService
from config import FEATURE_COLS
import phase3_full_run1 as p3
from openpyxl import Workbook

outdir=ROOT/'integrated_app/tests/audit_2026_11_28'
outdir.mkdir(parents=True, exist_ok=True)
proc=pd.read_csv(ROOT/'data/processed/eye_level_dataset.csv')
raw=pd.read_csv(ROOT/'data/raw/real_participants.csv')

# Build parity table rows
rows=[]
# feature-level parity: compare deployment compute_eye_features vs training formulas
# Training formulas from load_real_data/build_real_dataset/phase3: accuracy=total/25 in raw processed; min_font smallest passed; RT mean of 5; slopes from compute_latency_slope on all RT>0 points; A_max=max(0,25-0.4*age); cs=max(0.6,1-0.006*max(0,age-20))
for i in range(len(proc)):
    r=proc.iloc[i]
    eye={}
    for pfx,sizes in [('near',[8,5,3,2,1.5]),('far',[16,10,6,4,3])]:
        for s in sizes:
            k=f"{pfx}_rt_{str(s).replace('.','pt')}mm"; eye[k]=float(r[k])
            ck=f"{pfx}_correct_{str(s).replace('.','pt')}mm"; eye[ck]=float(r[ck])
            bk=f"{pfx}_blur_{str(s).replace('.','pt')}mm"
            if bk in r and not pd.isna(r[bk]): eye[bk]=float(r[bk])
    feat=build_feature_df(str(r['participant_id']),{'right':eye},float(r['age']),correct_format='binary_pass_flags_0_1').iloc[0]
    # expected from training processed columns
    checks=[
        ('near_min_font','smallest passed near size else 10.0', float(r['near_min_font_mm']), float(feat['near_min_font'])),
        ('far_min_font','smallest passed far size else 20.0', float(r['far_min_font_mm']), float(feat['far_min_font'])),
        ('near_response_time','mean(near_rt_*mm)', float(r['near_response_time_ms']), float(feat['near_response_time'])),
        ('far_response_time','mean(far_rt_*mm)', float(r['far_response_time_ms']), float(feat['far_response_time'])),
        ('age','pass-through', float(r['age']), float(feat['age'])),
        ('A_max','max(0,25-0.4*age)', max(0.0,25-0.4*float(r['age'])), float(feat['A_max'])),
        ('cs_factor','max(0.60,1-0.006*max(0,age-20))', max(0.60,1.0-0.006*max(0.0,float(r['age'])-20.0)), float(feat['cs_factor'])),
        ('latency_slope','-polyfit(RT vs size asc) over RT>0', float(r['latency_slope']) if 'latency_slope' in r else np.nan, float(feat['latency_slope'])),
        ('far_latency_slope','-polyfit(RT vs size asc) over RT>0', float(r['far_latency_slope']) if 'far_latency_slope' in r else np.nan, float(feat['far_latency_slope'])),
    ]
    for name,formula,exp,act in checks:
        rows.append({'row':i,'participant_id':r['participant_id'],'eye':r['eye'],'feature':name,'training_formula':formula,'expected':exp,'actual':act,'abs_diff':abs(exp-act) if pd.notna(exp) and pd.notna(act) else np.nan,'pass':abs(exp-act)<=1e-5 if pd.notna(exp) and pd.notna(act) else False})

parity_df=pd.DataFrame(rows)
# summarize
summary=parity_df.groupby('feature').agg(n=('pass','size'),passed=('pass','sum'),max_abs_diff=('abs_diff','max')).reset_index()
summary['pass_rate']=summary['passed']/summary['n']
summary.to_csv(outdir/'parity_summary.csv',index=False)
parity_df.to_csv(outdir/'parity_detail.csv',index=False)

# xlsx
wb=Workbook(); ws=wb.active; ws.title='summary'
ws.append(list(summary.columns))
for _,rr in summary.iterrows(): ws.append([rr[c] if not isinstance(rr[c],(np.floating,np.integer)) else float(rr[c]) for c in summary.columns])
ws2=wb.create_sheet('detail_sample')
cols=list(parity_df.columns); ws2.append(cols)
for _,rr in parity_df.head(5000).iterrows(): ws2.append([float(rr[c]) if isinstance(rr[c],(np.floating,np.integer)) else rr[c] for c in cols])
wb.save(ROOT/'training_deployment_parity.xlsx')

# model prediction regression tests
svc=InferenceService()
pred_rows=[]
# existing normal and myopia participants
proc2=proc.copy(); proc2['y_cls']=(proc2['sphere']<=-0.50).astype(int)
for label,subset in [('normal',proc2[proc2['y_cls']==0]),('myopia',proc2[proc2['y_cls']==1])]:
    pids=subset['participant_id'].drop_duplicates().head(5).tolist()
    for pid in pids:
        g=proc[proc['participant_id']==pid]
        eyes={}
        for _,r in g.iterrows():
            e={}
            for pfx,sizes in [('near',[8,5,3,2,1.5]),('far',[16,10,6,4,3])]:
                for s in sizes:
                    k=f"{pfx}_rt_{str(s).replace('.','pt')}mm"; e[k]=float(r[k])
                    ck=f"{pfx}_correct_{str(s).replace('.','pt')}mm"; e[ck]=float(r[ck])
                    bk=f"{pfx}_blur_{str(s).replace('.','pt')}mm"
                    if bk in r and not pd.isna(r[bk]): e[bk]=float(r[bk])
            eyes[r['eye']]=e
        age=float(g['age'].iloc[0])
        for mode,eye_payload in [('both',eyes),('right_only',{k:v for k,v in eyes.items() if k=='right'}),('left_only',{k:v for k,v in eyes.items() if k=='left'})]:
            if not eye_payload: continue
            feat=build_feature_df(str(pid),eye_payload,age,correct_format='binary_pass_flags_0_1')
            out=svc.predict(feat)
            for res in out['results']:
                pred_rows.append({'case':label,'participant_id':pid,'mode':mode,'eye':res['eye'],'sphere':res['sphere_d_mean'],'p_myopia':res['classification']['p_myopia_mean'],'label_cutoff':res['classification']['label_by_sphere_cutoff'],'true_label':label})
# compare before/after fix on identical valid input - "before" simulated by old formula on letter-count-style valid inputs? We cannot change model; use same model, show old feature calc vs new feature calc effect
sim_rows=[]
eye={f"near_rt_{str(s).replace('.','pt')}mm":900+i*50 for i,s in enumerate([8,5,3,2,1.5])}
eye.update({f"far_rt_{int(s)}mm":900+i*50 for i,s in enumerate([16,10,6,4,3])})
for s in ['8mm','5mm','3mm','2mm','1pt5mm']: eye[f"near_correct_{s}"]=5; eye[f"near_blur_{s}"]=0
for s in ['16mm','10mm','6mm','4mm','3mm']: eye[f"far_correct_{s}"]=5; eye[f"far_blur_{s}"]=0
feat_new=build_feature_df('sim',{'right':eye},25,correct_format='letter_counts_0_5')
out_new=svc.predict(feat_new)
# old buggy feature transform approximation
feat_old=feat_new.copy()
feat_old.loc[0,'near_accuracy']=np.mean([5,5,5,5,5])/6
feat_old.loc[0,'far_accuracy']=np.mean([5,5,5,5,5])/6
feat_old.loc[0,'near_min_font']=8.0; feat_old.loc[0,'far_min_font']=16.0
out_old=svc.predict(feat_old)
sim_rows.append({'scenario':'perfect_normal_letter_counts','before_fix_sphere':out_old['results'][0]['sphere_d_mean'],'before_fix_p':out_old['results'][0]['classification']['p_myopia_mean'],'after_fix_sphere':out_new['results'][0]['sphere_d_mean'],'after_fix_p':out_new['results'][0]['classification']['p_myopia_mean']})

pred_df=pd.DataFrame(pred_rows)
sim_df=pd.DataFrame(sim_rows)
with pd.ExcelWriter(ROOT/'model_prediction_regression_tests.xlsx') as w:
    pred_df.to_excel(w,'predictions',index=False)
    sim_df.to_excel(w,'before_after_fix',index=False)
with pd.ExcelWriter(ROOT/'feature_engineering_test_results.xlsx') as w:
    pd.DataFrame([json.load(open(outdir/'feature_engineering_test_results.json',encoding='utf-8'))]).to_excel(w,'summary',index=False)
    pd.DataFrame(json.load(open(outdir/'feature_engineering_test_results.json'))['results']).to_excel(w,'cases',index=False)

manifest={
 'timestamp':time.strftime('%Y-%m-%dT%H:%M:%S'),
 'scope':'false-positive audit fix verification',
 'no_retrain':True,'no_architecture_change':True,'cutoff_d':-0.5,
 'artifacts_modified':[
   'integrated_app/app_feature_engineering.py','integrated_app/validation.py','integrated_app/app.py','integrated_app/templates/index.html'
 ],
 'tests_run':[
   'integrated_app/tests/audit_2026_11_28/test_feature_engineering_audit.py',
   'integrated_app/tests/run_integration_tests.py',
   'py_compile integrated_app/*.py'
 ],
 'key_findings':{
   'accuracy_bug':'N_TRIALS_PER_SIZE=6 and mean(correct)/6; fixed to total_letters/25',
   'min_font_bug':'selected first passed in descending list; fixed to smallest passed size',
   'raw_v2_bug':'counts passed where 0/1 pass flags expected; fixed by emitting pass flags',
   'validation_bug':'accepted 0-1000; fixed to integer 0-5 with explicit format for ambiguous 0/1',
   'exact_reported_case_reproduced':False,
   'reported_case_reason':'Exact -1.69D/97.5% payload not found in repository; old-bug simulation can produce severe false myopia'
 },
 'parity_summary':'training_deployment_parity.xlsx',
 'prediction_regression':'model_prediction_regression_tests.xlsx'
}
json.dump(manifest, open(ROOT/'execution_manifest.json','w',encoding='utf-8'), indent=2)
print('ok')
