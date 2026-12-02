#!/usr/bin/env python3
import os, sys, json, traceback, subprocess, hashlib, importlib
from pathlib import Path
import numpy as np, pandas as pd, joblib

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'src'
OUT = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(SRC))
os.chdir(ROOT)

import phase3_run1_train as p3
import preprocess
from config import FEATURE_COLS

MODELS = ['Baseline_mean','Linear_Regression','Random_Forest','XGBoost','MLP','UV1','UV2']


def artifact_predict(artifact_path, df_te, task='reg'):
    obj = joblib.load(artifact_path)
    # v4 payload
    if isinstance(obj, dict) and obj.get('artifact_version') == 'v4':
        if 'model' in obj:
            model = obj['model']
            # UV models
            if hasattr(model, 'predict_full'):
                if obj['model_name'] in ('UV1',):
                    X = df_te[['participant_id','eye']+FEATURE_COLS].copy()
                else:
                    # UV2 - need to reconstruct extra cols from model/candidate? stored in model
                    # HybridUV2 stores extra_cols, extra_ff, use_fellow, use_deltas
                    from phase3_run1_train import prepare_uv_df
                    extra = tuple(getattr(model, 'extra_cols', ()))
                    extra_ff = bool(getattr(model, 'extra_ff', False))
                    X, _ = prepare_uv_df(df_te, extra_cols=extra, extra_ff=extra_ff)
                full = model.predict_full(X)
                col = 'sphere_pred' if 'sphere_pred' in full.columns else full.columns[0]
                return full[col].values.astype(float)
        if 'wrapper' in obj:
            w = obj['wrapper']
            if 'keras_path' in w:
                import tensorflow as tf
                kpath = Path(w.get('keras_abs_path') or (Path(artifact_path).parent / w['keras_path']))
                if not kpath.exists():
                    kpath = Path(artifact_path).parent / w['keras_path']
                km = tf.keras.models.load_model(kpath)
                Xraw = df_te[FEATURE_COLS].values.astype(float)
                tfm = w.get('transform')
                if tfm is None and 'preprocessor' in w:
                    tfm = w['preprocessor']
                if hasattr(tfm, 'transform_scaled'):
                    X = tfm.transform_scaled(Xraw)
                elif isinstance(tfm, dict) and 'preprocessor' in tfm:
                    X = tfm['preprocessor'].transform_scaled(Xraw)
                elif isinstance(tfm, dict) and 'transform' in tfm:
                    t = tfm['transform']
                    X = t(Xraw)[1] if callable(t) else t.transform_scaled(Xraw)
                elif callable(tfm):
                    X = tfm(Xraw)[1]
                else:
                    raise TypeError(f'Unsupported MLP transform type: {type(tfm)}')
                pred = km.predict(X, verbose=0).reshape(-1)
                return pred.astype(float)
            if 'estimator' in w:
                est = w['estimator']
                tfm = w['transform']
                Xraw = df_te[FEATURE_COLS].values.astype(float)
                if hasattr(tfm, 'transform_scaled'):
                    X = tfm.transform_scaled(Xraw)
                elif isinstance(tfm, dict) and 'preprocessor' in tfm:
                    X = tfm['preprocessor'].transform_scaled(Xraw)
                elif isinstance(tfm, dict) and 'transform' in tfm:
                    X = tfm['transform'](Xraw)[1]
                elif callable(tfm):
                    X = tfm(Xraw)[1]
                else:
                    raise TypeError(f'Unsupported transform type: {type(tfm)}')
                if hasattr(est, 'predict_proba') and task=='cls':
                    return est.predict_proba(X)[:,1].astype(float)
                return est.predict(X).astype(float)
    raise ValueError(f'Unrecognized artifact format: {type(obj)} keys={list(obj.keys()) if isinstance(obj,dict) else None}')


def worker(artifact_path, out_path):
    df = p3.load_eye_data()
    df_te = df[df.outer_fold==1].copy()
    pred = artifact_predict(artifact_path, df_te, task='reg')
    np.save(out_path, pred)
    print(json.dumps({'ok':True,'n':len(pred),'head':pred[:3].tolist()}))


def main():
    if len(sys.argv)>1 and sys.argv[1]=='--worker':
        worker(sys.argv[2], sys.argv[3])
        return
    p3.set_seeds(42)
    df = p3.load_eye_data()
    df_tr = df[df.outer_fold!=1].copy()
    df_te = df[df.outer_fold==1].copy()
    specs = p3.make_reg_models(gpu=True)
    # need uv2 selected
    uv2_cand, _ = p3.select_uv2_candidate('reg', df_tr, gpu=True)
    specs['UV2']['candidate'] = uv2_cand
    results=[]
    for m in MODELS:
        rec={'model':m}
        try:
            res = p3.fit_predict_one('reg', m, specs[m], df_tr, df_te, gpu=True, return_model=True)
            pred, prob, thr, meta, fitted = res
            pred = np.asarray(pred).astype(float).reshape(-1)
            art = OUT / f'{m}_v4_test.joblib'
            # save with v4 payload
            payload={'model_name':m,'task':'reg','outer_fold':1,'seed':42,'cutoff':-0.5,'feature_cols':FEATURE_COLS,'artifact_version':'v4'}
            if isinstance(fitted, dict) and fitted.get('keras_model') is not None:
                km=fitted.get('keras_model')
                kpath=OUT/f'{m}_v4_test.keras'
                km.save(kpath)
                w={k:v for k,v in fitted.items() if k!='keras_model'}
                if 'transform' in w and hasattr(w['transform'],'get_state'): w['preprocessor']=w['transform']
                w['keras_path']=kpath.name; w['keras_abs_path']=str(kpath)
                payload['wrapper']=w
            elif isinstance(fitted, dict):
                if 'transform' in fitted and hasattr(fitted['transform'],'get_state'): fitted['preprocessor']=fitted['transform']
                payload['wrapper']=fitted
            else:
                payload['model']=fitted
            joblib.dump(payload, art)
            rec['save']='ok'
            # same-process reload
            pred2 = artifact_predict(str(art), df_te, task='reg')
            rec['same_process_max_abs']=float(np.max(np.abs(pred-pred2)))
            # fresh process
            npy = OUT/f'{m}_v4_reload.npy'
            if npy.exists(): npy.unlink()
            cmd=[sys.executable, str(Path(__file__).resolve()), '--worker', str(art), str(npy)]
            r=subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=900)
            rec['fresh_exit']=r.returncode
            rec['fresh_stdout_tail']=r.stdout[-500:]
            if r.returncode==0 and npy.exists():
                pred3=np.load(npy)
                rec['fresh_process_max_abs']=float(np.max(np.abs(pred-pred3)))
                rec['fresh_n']=int(len(pred3))
            else:
                rec['fresh_process_max_abs']=None
                rec['fresh_err']= (r.stdout+'\n'+r.stderr)[-2000:]
            rec['status']='PASS' if rec.get('same_process_max_abs',1)<=1e-6 and rec.get('fresh_process_max_abs',1) is not None and rec['fresh_process_max_abs']<=1e-6 else 'FAIL'
        except Exception as e:
            rec['status']='FAIL'
            rec['error']=str(e)
            rec['trace']=traceback.format_exc()
        results.append(rec)
        print(json.dumps({k:v for k,v in rec.items() if k!='trace'}))
    (OUT/'serialization_test_results.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    # markdown
    lines=['# Serialization Tests (v4)','', '| Model | Save | Same-proc max abs diff | Fresh-proc max abs diff | Status |','|---|---|---:|---:|---|']
    for r in results:
        lines.append(f"| {r['model']} | {r.get('save','-')} | {r.get('same_process_max_abs','-')} | {r.get('fresh_process_max_abs','-')} | {r.get('status','-')} |")
    (OUT/'serialization_test_report.md').write_text('\n'.join(lines),encoding='utf-8')
    overall='PASS' if all(r.get('status')=='PASS' for r in results) else 'FAIL'
    print('OVERALL',overall)
    sys.exit(0 if overall=='PASS' else 1)

if __name__=='__main__':
    main()
