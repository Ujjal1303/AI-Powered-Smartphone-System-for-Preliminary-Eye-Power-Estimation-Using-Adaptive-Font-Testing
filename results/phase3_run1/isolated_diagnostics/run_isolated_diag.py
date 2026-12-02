import os, sys, json, time, traceback, faulthandler, threading, platform, subprocess, datetime, hashlib, copy
from pathlib import Path
import numpy as np, pandas as pd, joblib

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results' / 'phase3_run1' / 'isolated_diagnostics'
OUT.mkdir(parents=True, exist_ok=True)
LOG = OUT / 'diagnostic_execution_log.txt'
MANIFEST = []

# unbuffered log
_logf = open(LOG, 'a', encoding='utf-8', buffering=1)

def log(msg, **kw):
    rec = {'ts': datetime.datetime.now().isoformat(timespec='seconds'), 'msg': msg, **kw}
    line = json.dumps(rec, default=str, ensure_ascii=False)
    print(line, flush=True)
    _logf.write(line + '\n')
    _logf.flush()

faulthandler.enable(file=_logf, all_threads=True)
faulthandler.dump_traceback_later(30, repeat=True, file=_logf)

sys.path.insert(0, str(ROOT / 'src'))
os.chdir(ROOT)

log('start', pid=os.getpid(), py=sys.version, platform=platform.platform(), cwd=str(ROOT))

def gpu_snap():
    try:
        r = subprocess.run(['nvidia-smi','--query-gpu=timestamp,utilization.gpu,memory.used,memory.total,temperature.gpu','--format=csv,noheader'], capture_output=True,text=True,timeout=10)
        return r.stdout.strip()
    except Exception as e:
        return f'err:{e}'

def proc_snap():
    try:
        import psutil
        p=psutil.Process()
        return {'cpu_pct':p.cpu_percent(interval=0.1),'rss_mb':p.memory_info().rss/1024/1024,'threads':p.num_threads(),'status':p.status()}
    except Exception:
        # fallback without psutil
        try:
            r=subprocess.run(['powershell','-NoProfile','-Command', f"Get-Process -Id {os.getpid()} | Select-Object CPU,WorkingSet64,Threads | ConvertTo-Json -Compress"], capture_output=True,text=True,timeout=10)
            return {'fallback':r.stdout.strip()}
        except Exception as e:
            return {'err':str(e)}

# import after setup
try:
    import phase3_run1_train as p3
    import preprocess as pre
    import uv_model, uv_model_v2
    from uv_model_v2 import HybridUV2
    log('imports_ok')
except Exception as e:
    log('imports_fail', error=str(e), trace=traceback.format_exc())
    raise

log('env', tf=getattr(__import__('tensorflow'), '__version__', None), xgb=__import__('xgboost').__version__, cat=__import__('catboost').__version__, sklearn=__import__('sklearn').__version__)

# load exact fold
df = p3.load_eye_data()
df_tr = df[df.outer_fold!=1].copy(); df_te=df[df.outer_fold==1].copy()
log('fold_loaded', n_tr=len(df_tr), n_te=len(df_te), tr_pids=int(df_tr.participant_id.nunique()), te_pids=int(df_te.participant_id.nunique()), overlap=sorted(set(df_tr.participant_id)&set(df_te.participant_id)))

# reuse exact UV2 candidate selection? We know selected is uv2_run_uv2_selected from confirmation. Verify.
try:
    uv2_cand, cand_rows = p3.select_uv2_candidate('reg', df_tr, gpu=True)
    log('uv2_selection', selected=uv2_cand['name'], rows=[{k:v for k,v in r.items() if k!='cand'} for r in cand_rows])
except Exception as e:
    log('uv2_selection_fail', error=str(e), trace=traceback.format_exc())
    uv2_cand = p3.uv2_fixed_candidates()[1] # run_uv2_selected known
    log('uv2_selection_fallback_used', selected=uv2_cand['name'])

# Prepare common preprocessor (match phase3_run1_train)
Xtr_raw_df = df_tr[['participant_id','eye']+p3.FEATURE_COLS].copy()
Xte_raw_df = df_te[['participant_id','eye']+p3.FEATURE_COLS].copy()
Xtr_raw = df_tr[p3.FEATURE_COLS].values.astype(float)
Xte_raw = df_te[p3.FEATURE_COLS].values.astype(float)
log('preprocess_ok', Xtr_raw=Xtr_raw.shape, Xte_raw=Xte_raw.shape)
log('snap', gpu=gpu_snap(), proc=proc_snap())

results = {}

# STEP 3 UV1 isolated
uv1_report = []
def uv1_diag():
    name='UV1'
    r={'name':name,'status':'started'}
    try:
        log('uv1_start', gpu=gpu_snap(), proc=proc_snap())
        log('uv1_init')
        old1,old2=uv_model.MYOPIA_CUTOFF, uv_model_v2.MYOPIA_CUTOFF
        uv_model.MYOPIA_CUTOFF=-0.50; uv_model_v2.MYOPIA_CUTOFF=-0.50
        try:
            m = uv_model.UVModel()
            log('uv1_model_created')
            log('uv1_fit_start')
            t0=time.time()
            m.fit(Xtr_raw_df, df_tr['sphere'].values.astype(float), df_tr['participant_id'].values)
            log('uv1_fit_done', sec=round(time.time()-t0,2), gpu=gpu_snap(), proc=proc_snap())
            log('uv1_predict_start')
            full = m.predict_full(Xte_raw_df)
            for c in ['sphere_pred','pred_sphere','prediction','y_pred','base_pred']:
                if c in full.columns: col=c; break
            else: col=full.columns[-1]
            pred = full[col].values.astype(float)
            log('uv1_pred_col', col=col, cols=list(full.columns))
            pred = np.asarray(pred).reshape(-1)
            log('uv1_predict_done', n=len(pred), pred_head=pred[:5].tolist(), sec_total=round(time.time()-t0,2))
            r['status']='ok'; r['n_pred']=int(len(pred))
            # serialization
            art = OUT/'uv1_fold1_model.joblib'
            pred_path = OUT/'uv1_fold1_predictions.csv'
            log('uv1_save_start', path=str(art))
            joblib.dump(m, art)
            log('uv1_save_done', size=art.stat().st_size)
            pd.DataFrame({'participant_id':df_te['participant_id'].values,'eye':df_te['eye'].values,'sphere_true':df_te['sphere'].values,'y_pred':pred}).to_csv(pred_path,index=False)
            log('uv1_pred_saved', path=str(pred_path))
            # reopen
            m2=joblib.load(art)
            f2=m2.predict_full(Xte_raw_df)
            for c in ['sphere_pred','pred_sphere','prediction','y_pred','base_pred']:
                if c in f2.columns: col2=c; break
            else: col2=f2.columns[-1]
            p2=f2[col2].values.astype(float)
            close=float(np.max(np.abs(p2-pred))) if len(pred) else 0.0
            log('uv1_reopen_ok', max_abs_diff=close)
            r['reopen_max_abs_diff']=close
            results['uv1_pred']=pred
        finally:
            uv_model.MYOPIA_CUTOFF=old1; uv_model_v2.MYOPIA_CUTOFF=old2
    except Exception as e:
        r['status']='fail'; r['error']=str(e); r['trace']=traceback.format_exc()
        log('uv1_fail', error=str(e), trace=traceback.format_exc())
    return r

# STEP 4 UV2 isolated
def uv2_diag():
    name='UV2'
    r={'name':name,'status':'started','selected':uv2_cand['name']}
    try:
        log('uv2_start', gpu=gpu_snap(), proc=proc_snap(), candidate=uv2_cand['name'])
        old1,old2=uv_model.MYOPIA_CUTOFF, uv_model_v2.MYOPIA_CUTOFF
        uv_model.MYOPIA_CUTOFF=-0.50; uv_model_v2.MYOPIA_CUTOFF=-0.50
        try:
            cand2=copy.deepcopy(uv2_cand)
            ec=cand2.get('extra_cols',())
            if isinstance(ec,str): ec=p3.raw_v2_extra_cols(df_tr) if ec=='RAW_V2' else ()
            cand2['extra_cols']=tuple(ec)
            extra=cand2.get('extra_cols',()); extra_ff=cand2.get('extra_ff',False)
            cand2.pop('name',None); cand2.pop('score_mae',None); cand2.pop('score_f1',None)
            log('uv2_candidate_resolved', extra_cols=list(extra), extra_ff=extra_ff, learners=list(cand2.get('learners',())), meta_kind=cand2.get('meta_kind'))
            Xtr_h, _ = p3.prepare_uv_df(df_tr, extra_cols=extra, extra_ff=extra_ff)
            Xte_h, _ = p3.prepare_uv_df(df_te, extra_cols=extra, extra_ff=extra_ff)
            log('uv2_features_ready', Xtr_h=Xtr_h.shape, Xte_h=Xte_h.shape)
            log('uv2_patch_gpu_start')
            orig_make = p3._patch_uv2_gpu(enable=True)
            try:
                log('uv2_model_create')
                m = HybridUV2(**cand2)
                log('uv2_fit_start')
                t0=time.time()
                m.fit(Xtr_h, df_tr['sphere'].values.astype(float), df_tr['participant_id'].values)
                log('uv2_fit_done', sec=round(time.time()-t0,2), gpu=gpu_snap(), proc=proc_snap())
                log('uv2_predict_start')
                full = m.predict_full(Xte_h)
                col=next((c for c in ['sphere_pred','pred_sphere','prediction','y_pred','base_pred'] if c in full.columns), full.columns[-1]); pred=full[col].values.astype(float); log('uv2_pred_col',col=col,cols=list(full.columns))
                log('uv2_predict_done', n=len(pred), pred_head=pred[:5].tolist(), sec_total=round(time.time()-t0,2))
            finally:
                uv_model_v2._make = orig_make
            r['status']='ok'; r['n_pred']=int(len(pred))
            art = OUT/'uv2_fold1_model.joblib'
            pred_path = OUT/'uv2_fold1_predictions.csv'
            log('uv2_save_start', path=str(art))
            joblib.dump(m, art)
            log('uv2_save_done', size=art.stat().st_size)
            pd.DataFrame({'participant_id':df_te['participant_id'].values,'eye':df_te['eye'].values,'sphere_true':df_te['sphere'].values,'y_pred':pred}).to_csv(pred_path,index=False)
            log('uv2_pred_saved')
            m2=joblib.load(art)
            f2=m2.predict_full(Xte_h); col2=next((c for c in ['sphere_pred','pred_sphere','prediction','y_pred','base_pred'] if c in f2.columns), f2.columns[-1]); p2=f2[col2].values.astype(float)
            close=float(np.max(np.abs(p2-pred)))
            log('uv2_reopen_ok', max_abs_diff=close)
            r['reopen_max_abs_diff']=close
            results['uv2_pred']=pred
        finally:
            uv_model.MYOPIA_CUTOFF=old1; uv_model_v2.MYOPIA_CUTOFF=old2
    except Exception as e:
        r['status']='fail'; r['error']=str(e); r['trace']=traceback.format_exc()
        log('uv2_fail', error=str(e), trace=traceback.format_exc())
    return r

if __name__=='__main__':
    which = sys.argv[1] if len(sys.argv)>1 else 'all'
    summary={}
    if which in ('all','uv1'):
        summary['uv1']=uv1_diag()
    if which in ('all','uv2'):
        summary['uv2']=uv2_diag()
    (OUT/'isolated_summary.json').write_text(json.dumps(summary, indent=2, default=str), encoding='utf-8')
    log('done', summary=summary, gpu=gpu_snap(), proc=proc_snap())
