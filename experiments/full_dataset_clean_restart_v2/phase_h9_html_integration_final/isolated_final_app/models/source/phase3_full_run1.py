#!/usr/bin/env python3
"""Phase 3 Full Run 1 - Complete nested CV training.
Frozen protocol: Phase 2 / Phase 2.1. No outer-test tuning. -0.50D cutoff.
New versioned outputs only: results/phase3_full_run1/.
"""
from __future__ import annotations
import os, sys, json, time, warnings, traceback, hashlib, platform, subprocess, random, copy, faulthandler, signal, threading, gc
from pathlib import Path
from datetime import datetime
import numpy as np
import pandas as pd

warnings.filterwarnings('ignore')
os.environ.setdefault('PYTHONHASHSEED', '42')
faulthandler.enable(all_threads=True)
try:
    sys.stdout.reconfigure(line_buffering=True)
except Exception:
    pass
try:
    sys.stderr.reconfigure(line_buffering=True)
except Exception:
    pass

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from config import FEATURE_COLS, RANDOM_STATE
from preprocess import fit_transforms
from feature_engineering import compute_latency_slope, compute_far_latency_slope
import uv_model
import uv_model_v2
from uv_model import UVModel, add_uv_features
from uv_model_v2 import HybridUV2, build_v2_features, v2_feature_cols

from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import (mean_absolute_error, mean_squared_error, r2_score,
                             median_absolute_error, accuracy_score, precision_score,
                             recall_score, f1_score, roc_auc_score, average_precision_score,
                             brier_score_loss, confusion_matrix)
from sklearn.dummy import DummyRegressor, DummyClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.utils.class_weight import compute_sample_weight
import xgboost as xgb
import joblib

SEED = 42
MYOPIA_CUTOFF = -0.50
N_OUTER = 5
N_INNER = 5
OUT = ROOT / 'results' / 'phase3_run1'
PRED_DIR = OUT / 'predictions'
MODEL_DIR = OUT / 'models'
LOG_DIR = OUT / 'logs'
TABLE_DIR = OUT / 'tables'
CFG_DIR = OUT / 'config'
for d in [PRED_DIR, MODEL_DIR, LOG_DIR, TABLE_DIR, CFG_DIR]:
    d.mkdir(parents=True, exist_ok=True)

GPU_LOG = []
RUN_LOG = []
TRACE_LOG = []
_MONITOR = {'stop': False}


def _proc_mem_mb():
    try:
        import psutil
        return round(psutil.Process().memory_info().rss / 1024 / 1024, 1)
    except Exception:
        pass
    try:
        r = subprocess.run(['powershell','-NoProfile','-Command', f"(Get-Process -Id {os.getpid()}).WorkingSet64"], capture_output=True,text=True,timeout=10)
        v=r.stdout.strip()
        return round(int(v)/1024/1024,1) if v else None
    except Exception:
        return None

def _thread_dump():
    frames = sys._current_frames()
    out=[]
    for tid, fr in frames.items():
        name = next((t.name for t in threading.enumerate() if t.ident==tid), str(tid))
        stack=''.join(traceback.format_stack(fr))
        out.append(f'--- THREAD {name} ({tid}) ---\n{stack}')
    return '\n'.join(out)

def log(msg):
    ts = datetime.now().isoformat(timespec='seconds')
    line = f'[{ts}] {msg}'
    print(line, flush=True)
    RUN_LOG.append(line)
    TRACE_LOG.append(line)
    try:
        (LOG_DIR/'run_live.log').write_text('\n'.join(RUN_LOG[-2000:]), encoding='utf-8')
        with (LOG_DIR/'execution_trace.log').open('a', encoding='utf-8') as f:
            f.write(line+'\n')
    except Exception:
        pass

def stage(msg, **kw):
    rec={'stage':msg, **kw, 'mem_mb':_proc_mem_mb(), 'gpu':gpu_snapshot()}
    record_event('stage', **rec)

def gpu_snapshot():
    try:
        out = subprocess.check_output([
            'nvidia-smi','--query-gpu=timestamp,name,utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw',
            '--format=csv,noheader,nounits'], text=True, timeout=10).strip()
        return out
    except Exception as e:
        return f'ERR:{e}'

def record_event(event, **kw):
    rec = {'time': datetime.now().isoformat(timespec='seconds'), 'event': event}
    rec.update(kw)
    rec.setdefault('gpu', gpu_snapshot())
    rec.setdefault('mem_mb', _proc_mem_mb())
    GPU_LOG.append(rec)
    log(f'{event} { {k:v for k,v in kw.items()} }')
    try:
        (LOG_DIR/'gpu_events_live.json').write_text(json.dumps(GPU_LOG[-500:], indent=2, default=str), encoding='utf-8')
    except Exception:
        pass

def start_monitor(interval=15):
    _MONITOR['stop']=False
    def _run():
        while not _MONITOR['stop']:
            try:
                record_event('monitor', threads=threading.active_count())
                with (LOG_DIR/'thread_dump_live.txt').open('w', encoding='utf-8') as f:
                    f.write(_thread_dump())
            except Exception:
                pass
            for _ in range(interval):
                if _MONITOR['stop']: break
                time.sleep(1)
    t=threading.Thread(target=_run, daemon=True, name='monitor')
    t.start()
    try:
        faulthandler.dump_traceback_later(interval, repeat=True, file=open(LOG_DIR/'faulthandler.log','a',encoding='utf-8',buffering=1), exit=False)
    except Exception:
        pass
    return t

def stop_monitor():
    _MONITOR['stop']=True
    try:
        faulthandler.cancel_dump_traceback_later()
    except Exception:
        pass

def set_seeds(seed=SEED):
    random.seed(seed)
    np.random.seed(seed)
    os.environ['PYTHONHASHSEED'] = str(seed)
    try:
        import tensorflow as tf
        tf.keras.utils.set_random_seed(seed)
    except Exception:
        pass

def load_eye_data():
    df = pd.read_csv(ROOT / 'data/processed/eye_level_dataset.csv')
    rename = {'near_min_font_mm':'near_min_font','near_response_time_ms':'near_response_time',
              'far_min_font_mm':'far_min_font','far_response_time_ms':'far_response_time'}
    df = df.rename(columns=rename).copy()
    def _slope(row, prefix):
        pts={}
        for c in row.index:
            if c.startswith(prefix) and 'rt_' in c:
                s=c.split('rt_')[-1].replace('mm','').replace('pt','.')
                try: sz=float(s)
                except: continue
                try: v=float(row[c])
                except: continue
                if np.isfinite(v) and v>0: pts[sz]=v
        return pts
    df['latency_slope'] = df.apply(lambda r: compute_latency_slope(_slope(r,'near_')), axis=1)
    df['far_latency_slope'] = df.apply(lambda r: compute_far_latency_slope(_slope(r,'far_')), axis=1)
    age = pd.to_numeric(df['age'], errors='coerce')
    df['A_max'] = np.maximum(0, 25 - 0.4*age)
    df['cs_factor'] = np.maximum(0.60, 1.0 - 0.006*np.maximum(0, age-20))
    for c in FEATURE_COLS:
        if c not in df.columns:
            raise ValueError(f'Missing feature {c}')
    df['participant_id'] = pd.to_numeric(df['participant_id'], errors='coerce').astype(int)
    df['eye'] = df['eye'].astype(str).str.lower()
    df['sphere'] = pd.to_numeric(df['sphere'], errors='coerce')
    df['y_cls'] = (df['sphere'] <= MYOPIA_CUTOFF).astype(int)
    df['participant_label_m050'] = df.groupby('participant_id')['y_cls'].transform(lambda x: 1 if (x==1).any() else 0)
    # attach frozen fold assignment
    fa = pd.read_csv(ROOT / 'results/phase2/fold_assignment.csv')
    fa['participant_id'] = pd.to_numeric(fa['participant_id'], errors='coerce').astype(int)
    fa['eye'] = fa['eye'].astype(str).str.lower()
    df = df.merge(fa[['participant_id','eye','outer_fold','inner_fold']], on=['participant_id','eye'], how='left', validate='one_to_one')
    if df['outer_fold'].isna().any():
        raise ValueError('Missing outer_fold for some rows')
    df['outer_fold'] = df['outer_fold'].astype(int)
    df['inner_fold'] = df['inner_fold'].astype(str)
    return df

def participant_strata(df):
    p = df.groupby('participant_id').agg(y=('participant_label_m050','first')).reset_index().sort_values('participant_id')
    return p


def make_reg_models(gpu=True):
    xgb_dev = 'cuda' if gpu else 'cpu'
    models = {
        'Baseline_mean': {'kind':'baseline_reg'},
        'Linear_Regression': {'kind':'sk_reg', 'est': LinearRegression()},
        'Random_Forest': {'kind':'sk_reg', 'est': RandomForestRegressor(n_estimators=200, max_features='sqrt', random_state=SEED, n_jobs=1)},
        'XGBoost': {'kind':'sk_reg', 'est': xgb.XGBRegressor(n_estimators=200, max_depth=6, learning_rate=0.1, random_state=SEED, n_jobs=1, objective='reg:squarederror', tree_method='hist', device=xgb_dev)},
        'MLP': {'kind':'keras_reg'},
        'UV1': {'kind':'uv1_reg'},
        'UV2': {'kind':'uv2_reg'},
    }
    return models

def make_cls_models(gpu=True):
    xgb_dev = 'cuda' if gpu else 'cpu'
    models = {
        'Baseline_majority': {'kind':'baseline_cls'},
        'Logistic_Regression': {'kind':'sk_cls', 'est': LogisticRegression(max_iter=1000, class_weight='balanced', random_state=SEED)},
        'Random_Forest': {'kind':'sk_cls', 'est': RandomForestClassifier(n_estimators=200, class_weight='balanced', random_state=SEED, n_jobs=1)},
        'XGBoost': {'kind':'sk_cls', 'est': xgb.XGBClassifier(n_estimators=200, max_depth=6, learning_rate=0.1, random_state=SEED, n_jobs=1, eval_metric='logloss', tree_method='hist', device=xgb_dev)},
        'MLP': {'kind':'keras_cls'},
        'UV1': {'kind':'uv1_cls'},
        'UV2': {'kind':'uv2_cls'},
    }
    return models

def build_mlp(input_dim, task):
    import tensorflow as tf
    tf.keras.utils.set_random_seed(SEED)
    inp = tf.keras.layers.Input(shape=(input_dim,))
    x = tf.keras.layers.Dense(64, activation='relu')(inp)
    x = tf.keras.layers.Dropout(0.2)(x)
    x = tf.keras.layers.Dense(32, activation='relu')(x)
    if task=='reg':
        out = tf.keras.layers.Dense(1)(x)
        model = tf.keras.Model(inp, out)
        model.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss='huber', metrics=['mae'])
    else:
        out = tf.keras.layers.Dense(1, activation='sigmoid')(x)
        model = tf.keras.Model(inp, out)
        model.compile(optimizer=tf.keras.optimizers.Adam(1e-3), loss='binary_crossentropy', metrics=['accuracy'])
    return model

def fit_keras(model, Xtr, ytr, groups_tr, task):
    import tensorflow as tf
    cb = [tf.keras.callbacks.EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)]
    sw = compute_sample_weight('balanced', ytr) if task=='cls' else None
    n_groups = len(np.unique(groups_tr)) if groups_tr is not None else 0
    if n_groups >= 5:
        gss = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED) # not for split; use GroupShuffleSplit
    # simple grouped val carveout
    from sklearn.model_selection import GroupShuffleSplit
    if groups_tr is not None and len(np.unique(groups_tr)) >= 5:
        gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED)
        idx = np.arange(len(ytr))
        strat = ytr if task=='cls' else (pd.cut(ytr, bins=[-99,-4,-2,-0.5,0.01], labels=False, include_lowest=True))
        tr_i, va_i = next(gss.split(idx, strat, groups_tr))
        model.fit(Xtr[tr_i], ytr[tr_i], sample_weight=sw[tr_i] if sw is not None else None,
                  validation_data=(Xtr[va_i], ytr[va_i], sw[va_i] if sw is not None else None),
                  epochs=100, batch_size=32, verbose=0, callbacks=cb)
    else:
        model.fit(Xtr, ytr, sample_weight=sw, validation_split=0.2, epochs=100, batch_size=32, verbose=0, callbacks=cb)
    return model


def uv2_fixed_candidates():
    # Pre-registered, frozen. No outer-test selection. Inner CV chooses among these only.
    common = dict(n_splits=5, random_state=SEED, interval=0.92, band=0.15, referral_width=1.5, disagree_quantile=0.90, tail_weight=False)
    return [
        {'name':'uv2_v3default', **common, 'learners':('ridge','et','xgb','rf','cat'), 'use_fellow':True, 'use_deltas':True, 'extra_cols':(), 'extra_ff':False, 'meta_alpha':1.0, 'meta_kind':'ridge'},
        {'name':'uv2_run_uv2_selected', **common, 'learners':('et','rf','xgb'), 'use_fellow':True, 'use_deltas':False, 'extra_cols':'RAW_V2', 'extra_ff':True, 'meta_alpha':25.0, 'meta_kind':'ridge'},
    ]

def raw_v2_extra_cols(df):
    # same as run_uv_v2 main_cfg: raw near/far rt/correct/blur cols present
    cols = []
    for pfx in ['near','far']:
        for t in ['rt','correct','blur']:
            cols += [c for c in df.columns if c.startswith(f'{pfx}_{t}_')]
    return cols

def prepare_uv_df(df_subset, extra_cols=(), extra_ff=False):
    cols = ['participant_id','eye'] + [c for c in FEATURE_COLS if c in df_subset.columns]
    extra = list(extra_cols)
    for c in extra:
        if c in df_subset.columns and c not in cols:
            cols.append(c)
    return df_subset[cols].copy(), extra

def _patch_uv2_gpu(enable=True):
    """Temporarily patch uv_model_v2.make_learner for GPU acceleration. Preserves architecture/hparams."""
    orig = uv_model_v2.make_learner
    def patched(name, seed):
        if name == "cat" and enable:
            from catboost import CatBoostRegressor
            return CatBoostRegressor(iterations=300, depth=4, learning_rate=0.05, l2_leaf_reg=5.0,
                                     random_seed=seed, verbose=False, allow_writing_files=False,
                                     task_type='GPU', devices='0')
        if name in ("xgb", "xgbh") and enable:
            import xgboost as xgb
            if name == "xgb":
                return xgb.XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05, subsample=0.8,
                                        colsample_bytree=0.8, reg_lambda=5.0, min_child_weight=1,
                                        random_state=seed, n_jobs=1, verbosity=0, tree_method='hist', device='cuda')
            return xgb.XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.03, subsample=0.8,
                                    colsample_bytree=0.8, reg_lambda=2.0, min_child_weight=3,
                                    random_state=seed, n_jobs=1, verbosity=0,
                                    objective='reg:pseudohubererror', tree_method='hist', device='cuda')
        return orig(name, seed)
    uv_model_v2.make_learner = patched
    return orig

def fit_predict_one(task, model_name, spec, df_tr, df_te, gpu=True, return_model=False):
    """Return predictions, metadata, and optionally fitted model. Fit on df_tr only."""
    set_seeds(SEED)
    y_tr = df_tr['sphere'].values.astype(float) if task=='reg' else df_tr['y_cls'].values.astype(int)
    y_te = df_te['sphere'].values.astype(float) if task=='reg' else df_te['y_cls'].values.astype(int)
    groups_tr = df_tr['participant_id'].values
    kind = spec['kind']
    meta = {'model':model_name,'task':task,'kind':kind,'gpu_used':False,'fallback':False,'error':None}

    if kind in ('baseline_reg','baseline_cls','sk_reg','sk_cls','keras_reg','keras_cls'):
        Xtr_raw = df_tr[FEATURE_COLS].values.astype(float)
        Xte_raw = df_te[FEATURE_COLS].values.astype(float)
        tfm = fit_transforms(Xtr_raw, FEATURE_COLS)
        Xtr = tfm['transform'](Xtr_raw)[1]
        Xte = tfm['transform'](Xte_raw)[1]
        if kind=='baseline_reg':
            est = DummyRegressor(strategy='mean'); est.fit(Xtr, y_tr)
            pred = est.predict(Xte); fitted_obj={'estimator':est,'transform':tfm}; return (pred, None, None, meta, fitted_obj) if return_model else (pred, None, None, meta)
        if kind=='baseline_cls':
            est = DummyClassifier(strategy='most_frequent'); est.fit(Xtr, y_tr)
            prob = est.predict_proba(Xte)[:,1]; pred = (prob>=0.5).astype(int); fitted_obj={'estimator':est,'transform':tfm}; return (pred, prob, 0.5, meta, fitted_obj) if return_model else (pred, prob, 0.5, meta)
        if kind=='sk_reg':
            est = copy.deepcopy(spec['est']); est.fit(Xtr, y_tr); pred = est.predict(Xte)
            meta['gpu_used'] = bool(getattr(est,'device',None)=='cuda' or getattr(est,'get_params',lambda:{})().get('device')=='cuda')
            fitted_obj={'estimator':est,'transform':tfm}
            return (pred, None, None, meta, fitted_obj) if return_model else (pred, None, None, meta)
        if kind=='sk_cls':
            est = copy.deepcopy(spec['est'])
            params = est.get_params() if hasattr(est,'get_params') else {}
            if params.get('device')=='cuda':
                sw = compute_sample_weight('balanced', y_tr)
                est.fit(Xtr, y_tr, sample_weight=sw)
                meta['gpu_used']=True
            else:
                est.fit(Xtr, y_tr)
            prob = est.predict_proba(Xte)[:,1] if hasattr(est,'predict_proba') else est.predict(Xte)
            pred = (prob>=0.5).astype(int)
            fitted_obj={'estimator':est,'transform':tfm}
            return (pred, prob, 0.5, meta, fitted_obj) if return_model else (pred, prob, 0.5, meta)
        if kind in ('keras_reg','keras_cls'):
            taskk = 'reg' if kind=='keras_reg' else 'cls'
            import tensorflow as tf
            stage('mlp_tf_device_set', model=model_name)
            with tf.device('/CPU:0'):
                model = build_mlp(Xtr.shape[1], taskk)
                fit_keras(model, Xtr, y_tr, groups_tr, taskk)
                if taskk=='reg':
                    pred = model.predict(Xte, verbose=0).reshape(-1)
                    fitted_obj={'keras_model':model,'transform':tfm}
                    out=(pred, None, None, meta, fitted_obj) if return_model else (pred, None, None, meta)
                else:
                    prob = model.predict(Xte, verbose=0).reshape(-1)
                    pred = (prob>=0.5).astype(int)
                    fitted_obj={'keras_model':model,'transform':tfm}
                    out=(pred, prob, 0.5, meta, fitted_obj) if return_model else (pred, prob, 0.5, meta)
            # Controlled TF cleanup after MLP to reduce post-MLP native-state interference.
            # No model/config/cutoff change; CPU-only MLP; same outputs expected.
            stage('mlp_tf_cleanup_start', model=model_name)
            try:
                tf.keras.backend.clear_session()
            except Exception as e:
                record_event('mlp_tf_cleanup_error', model=model_name, error=str(e), trace=traceback.format_exc())
            gc.collect()
            stage('mlp_tf_cleanup_done', model=model_name)
            return out

    if kind in ('uv1_reg','uv1_cls','uv2_reg','uv2_cls'):
        # UV models: work on raw df with feature cols; they do internal handling
        # lock cutoff to -0.50
        old_uv1 = uv_model.MYOPIA_CUTOFF
        old_uv2 = uv_model_v2.MYOPIA_CUTOFF
        uv_model.MYOPIA_CUTOFF = MYOPIA_CUTOFF
        uv_model_v2.MYOPIA_CUTOFF = MYOPIA_CUTOFF
        try:
            if kind.startswith('uv1'):
                stage('uv1_init_start', task=task, model=model_name)
                Xtr_h = df_tr[['participant_id','eye']+FEATURE_COLS].copy()
                Xte_h = df_te[['participant_id','eye']+FEATURE_COLS].copy()
                stage('uv1_features_ready', Xtr=Xtr_h.shape, Xte=Xte_h.shape)
                model = UVModel(n_splits=5, random_state=SEED)
                stage('uv1_model_created', model=model_name)
                orig_make = _patch_uv2_gpu(enable=gpu) # no-op for UV1, but safe
                uv_model_v2.make_learner = orig_make
                stage('uv1_fit_start', model=model_name)
                model.fit(Xtr_h, df_tr['sphere'].values.astype(float), groups_tr)
                stage('uv1_fit_done', model=model_name)
                stage('uv1_predict_start', model=model_name)
                full = model.predict_full(Xte_h)
                stage('uv1_predict_done', model=model_name, n=len(full))
                if task=='reg':
                    out=(full['sphere_pred'].values.astype(float), full.get('p_myopia', pd.Series(np.nan,index=full.index)).values, getattr(model,'threshold_',0.5), meta)
                    return (*out, model) if return_model else out
                else:
                    prob = full['p_myopia'].values.astype(float)
                    thr = float(getattr(model,'threshold_',0.5))
                    pred = (prob>=thr).astype(int)
                    out=(pred, prob, thr, meta)
                    return (*out, model) if return_model else out
            else:
                stage('uv2_init_start', task=task, model=model_name)
                cand = spec['candidate']
                extra = cand.get('extra_cols',())
                if extra == 'RAW_V2': extra = raw_v2_extra_cols(df_tr)
                extra_ff = bool(cand.get('extra_ff',False))
                stage('uv2_extra_resolved', extra_n=len(list(extra)) if not isinstance(extra,str) else -1, extra_ff=extra_ff)
                Xtr_h, extra_list = prepare_uv_df(df_tr, extra_cols=extra, extra_ff=extra_ff)
                Xte_h, _ = prepare_uv_df(df_te, extra_cols=extra, extra_ff=extra_ff)
                stage('uv2_features_ready', Xtr=Xtr_h.shape, Xte=Xte_h.shape)
                cand2 = {k:v for k,v in cand.items() if k!='name'}
                cand2['extra_cols'] = extra  # resolved list, not 'RAW_V2' sentinel
                orig_make = _patch_uv2_gpu(enable=gpu)
                try:
                    model = HybridUV2(**cand2)
                    stage('uv2_model_created', learners=list(cand2.get('learners',())))
                    stage('uv2_fit_start', model=model_name)
                    model.fit(Xtr_h, df_tr['sphere'].values.astype(float), groups_tr)
                    stage('uv2_fit_done', model=model_name)
                    meta['gpu_used'] = bool(gpu and any(l in ('cat','xgb','xgbh') for l in cand.get('learners',())))
                    stage('uv2_predict_start', model=model_name)
                    full = model.predict_full(Xte_h)
                    stage('uv2_predict_done', model=model_name, n=len(full))
                finally:
                    uv_model_v2.make_learner = orig_make
                if task=='reg':
                    out=(full['sphere_pred'].values.astype(float), full.get('p_myopia', pd.Series(np.nan,index=full.index)).values, getattr(model,'threshold_',0.5), meta)
                    return (*out, model) if return_model else out
                else:
                    prob = full['p_myopia'].values.astype(float)
                    thr = float(getattr(model,'threshold_',0.5))
                    pred = (prob>=thr).astype(int)
                    out=(pred, prob, thr, meta)
                    return (*out, model) if return_model else out
        finally:
            uv_model.MYOPIA_CUTOFF = old_uv1
            uv_model_v2.MYOPIA_CUTOFF = old_uv2

    raise ValueError(f'Unknown kind {kind}')


def reg_metrics(y, p):
    y=np.asarray(y,float); p=np.asarray(p,float)
    return {
        'MAE': float(mean_absolute_error(y,p)),
        'RMSE': float(np.sqrt(mean_squared_error(y,p))),
        'R2': float(r2_score(y,p)) if len(np.unique(y))>1 else np.nan,
        'MedianAE': float(median_absolute_error(y,p)),
        'within_0.25D': float(np.mean(np.abs(y-p)<=0.25)),
        'within_0.50D': float(np.mean(np.abs(y-p)<=0.50)),
    }

def cls_metrics(y, pred, prob):
    y=np.asarray(y,int); pred=np.asarray(pred,int); prob=np.asarray(prob,float)
    tn,fp,fn,tp = confusion_matrix(y,pred,labels=[0,1]).ravel()
    out = {
        'Accuracy': float(accuracy_score(y,pred)),
        'Precision': float(precision_score(y,pred,zero_division=0)),
        'Recall': float(recall_score(y,pred,zero_division=0)),
        'F1': float(f1_score(y,pred,zero_division=0)),
        'Sensitivity': float(tp/(tp+fn)) if (tp+fn) else np.nan,
        'Specificity': float(tn/(tn+fp)) if (tn+fp) else np.nan,
        'ROC_AUC': float(roc_auc_score(y,prob)) if len(np.unique(y))>1 else np.nan,
        'PR_AUC': float(average_precision_score(y,prob)) if len(np.unique(y))>1 else np.nan,
        'Brier': float(brier_score_loss(y,prob)),
        'tn':int(tn),'fp':int(fp),'fn':int(fn),'tp':int(tp)
    }
    return out

def bootstrap_ci(values, n_boot=2000, seed=SEED, alpha=0.05):
    rng=np.random.default_rng(seed)
    vals=np.asarray(values, dtype=float)
    vals=vals[np.isfinite(vals)]
    if len(vals)==0: return (np.nan,np.nan,np.nan)
    boots=[]
    for _ in range(n_boot):
        s=rng.choice(vals, size=len(vals), replace=True)
        boots.append(np.mean(s))
    lo,hi=np.quantile(boots,[alpha/2,1-alpha/2])
    return float(np.mean(vals)), float(lo), float(hi)

def participant_level_table(pred_df, task):
    rows=[]
    for (model,split,participant_id), g in pred_df.groupby(['model','split','participant_id']):
        r={'model':model,'split':split,'participant_id':participant_id,'n_eyes':len(g),'outer_fold':g['outer_fold'].iloc[0]}
        if task=='reg':
            y=g['y_true'].astype(float).values; pv=g['y_pred'].astype(float).values
            r.update(reg_metrics(y,pv))
            r['SignedErrorMean']=float(np.mean(pv-y))
        else:
            y=g['y_true'].astype(int).values; pr=g['y_pred'].astype(int).values; pb=g['y_prob'].astype(float).values
            r['Accuracy']=float(np.mean(y==pr))
            r['Brier']=float(np.mean((pb-y)**2))
            r['y_true_any']=int(np.max(y))
            r['y_pred_any']=int(np.max(pr))
        rows.append(r)
    return pd.DataFrame(rows)

def summarize_metrics(pred_df, task):
    rows=[]
    for (model,split), g in pred_df.groupby(['model','split']):
        r={'model':model,'task':task,'split':split,'n_rows':len(g),'n_participants':g['participant_id'].nunique()}
        if task=='reg':
            m=reg_metrics(g.y_true,g.y_pred)
        else:
            m=cls_metrics(g.y_true,g.y_pred,g.y_prob)
        r.update(m)
        rows.append(r)
    return pd.DataFrame(rows)


def select_uv2_candidate(task, df_outer_tr, gpu=True):
    cands = uv2_fixed_candidates()
    inner_rows=[]
    for cand in cands:
        spec={'kind': 'uv2_reg' if task=='reg' else 'uv2_cls', 'candidate': cand}
        fold_metrics=[]
        for inner_fold in range(1, N_INNER+1):
            df_in_tr = df_outer_tr[df_outer_tr['inner_fold'].astype(str)!=str(inner_fold)].copy()
            df_in_va = df_outer_tr[df_outer_tr['inner_fold'].astype(str)==str(inner_fold)].copy()
            record_event('inner_fold_start', task=task, candidate=cand['name'], inner_fold=inner_fold, n_tr=len(df_in_tr), n_va=len(df_in_va))
            t0=time.time()
            try:
                pred, prob, thr, meta = fit_predict_one(task, cand['name'], spec, df_in_tr, df_in_va, gpu=gpu)
                if task=='reg':
                    m=reg_metrics(df_in_va['sphere'].values, pred)
                else:
                    m=cls_metrics(df_in_va['y_cls'].values, pred, prob)
                fold_metrics.append(m)
                record_event('inner_fold_done', task=task, candidate=cand['name'], inner_fold=inner_fold, sec=round(time.time()-t0,2), metric=m.get('MAE', m.get('F1')))
            except Exception as e:
                record_event('inner_fold_error', task=task, candidate=cand['name'], inner_fold=inner_fold, sec=round(time.time()-t0,2), error=str(e), trace=traceback.format_exc()[-1000:])
                fold_metrics.append({'MAE':np.nan,'R2':np.nan,'F1':np.nan,'ROC_AUC':np.nan})
        if task=='reg':
            score = np.nanmean([m.get('MAE',np.nan) for m in fold_metrics])
            inner_rows.append({'candidate':cand['name'],'score_mae':score,'cand':cand})
        else:
            score = np.nanmean([m.get('F1',np.nan) for m in fold_metrics])
            inner_rows.append({'candidate':cand['name'],'score_f1':score,'cand':cand})
        record_event('uv2_candidate_done', task=task, candidate=cand['name'], score=score)
    # selection
    if task=='reg':
        inner_rows=sorted(inner_rows, key=lambda r: (np.inf if np.isnan(r['score_mae']) else r['score_mae'], r['candidate']))
    else:
        inner_rows=sorted(inner_rows, key=lambda r: (-np.inf if np.isnan(r['score_f1']) else -r['score_f1'], r['candidate']))
    return inner_rows[0]['cand'], inner_rows

def _load_existing_preds():
    p=PRED_DIR/'outer_test_predictions_all.csv'
    if p.exists() and p.stat().st_size>0:
        try:
            df=pd.read_csv(p)
            if not df.empty: return df
        except Exception: pass
    p=PRED_DIR/'outer_test_predictions_checkpoint.csv'
    if p.exists() and p.stat().st_size>0:
        try:
            df=pd.read_csv(p)
            if not df.empty: return df
        except Exception: pass
    return pd.DataFrame()

def _load_existing_selection():
    p=TABLE_DIR/'uv2_inner_selection_log.csv'
    if p.exists() and p.stat().st_size>0:
        try: return pd.read_csv(p)
        except Exception: pass
    p=TABLE_DIR/'uv2_inner_selection_log_checkpoint.csv'
    if p.exists() and p.stat().st_size>0:
        try: return pd.read_csv(p)
        except Exception: pass
    return pd.DataFrame()

def _load_existing_failures():
    p=LOG_DIR/'failures.json'
    if p.exists() and p.stat().st_size>0:
        try: return json.loads(p.read_text(encoding='utf-8'))
        except Exception: pass
    p=LOG_DIR/'failures_checkpoint.json'
    if p.exists() and p.stat().st_size>0:
        try: return json.loads(p.read_text(encoding='utf-8'))
        except Exception: pass
    return []

def _completed_fold_model(pred_df):
    done=set()
    if pred_df is None or pred_df.empty: return done
    for (task,of,model),g in pred_df.groupby(['task','outer_fold','model']):
        if len(g)>0: done.add((str(task),int(of),str(model)))
    return done

def run_outer(tasks=None, outer_folds=None, debug_mode=False, resume=True):
    df = load_eye_data()
    record_event('data_loaded', n_rows=len(df), n_participants=df.participant_id.nunique(), myopia_m050=int(df.y_cls.sum()), normal_m050=int((1-df.y_cls).sum()))
    existing=_load_existing_preds() if resume else pd.DataFrame()
    all_preds=existing.to_dict('records') if not existing.empty else []
    sel_existing=_load_existing_selection() if resume else pd.DataFrame()
    selection_log=sel_existing.to_dict('records') if not sel_existing.empty else []
    failures=_load_existing_failures() if resume else []
    done=_completed_fold_model(existing)
    if done:
        record_event('resume_loaded', completed=len(done), rows=len(all_preds))
    tasks = tasks or ['reg','cls']
    for task in tasks:
        gpu = True
        for outer_fold in (outer_folds or list(range(1, N_OUTER+1))):
            df_tr = df[df.outer_fold!=outer_fold].copy()
            df_te = df[df.outer_fold==outer_fold].copy()
            assert set(df_tr.participant_id).isdisjoint(set(df_te.participant_id))
            record_event('outer_start', task=task, outer_fold=outer_fold, n_tr=len(df_tr), n_te=len(df_te), debug_mode=debug_mode)
            sel_done = any((str(r.get('task'))==task and int(r.get('outer_fold',-1))==outer_fold) for r in selection_log)
            if sel_done:
                uv2_name = [r.get('selected') for r in selection_log if str(r.get('task'))==task and int(r.get('outer_fold',-1))==outer_fold][-1]
                uv2_cand = next((c for c in uv2_fixed_candidates() if c['name']==uv2_name), uv2_fixed_candidates()[0])
                record_event('uv2_selection_resumed', task=task, outer_fold=outer_fold, selected=uv2_cand['name'])
            else:
                try:
                    uv2_cand, cand_rows = select_uv2_candidate(task, df_tr, gpu=gpu)
                    selection_log.append({'task':task,'outer_fold':outer_fold,'selected':uv2_cand['name'],'candidates':json.dumps([{k:v for k,v in r.items() if k!='cand'} for r in cand_rows], default=str)})
                    record_event('uv2_selected', task=task, outer_fold=outer_fold, selected=uv2_cand['name'])
                except Exception as e:
                    failures.append({'task':task,'outer_fold':outer_fold,'model':'UV2_selection','error':str(e),'trace':traceback.format_exc()})
                    record_event('uv2_selection_failed', task=task, outer_fold=outer_fold, error=str(e), trace=traceback.format_exc()[-1500:])
                    uv2_cand = uv2_fixed_candidates()[0]

            specs = make_reg_models(gpu=gpu) if task=='reg' else make_cls_models(gpu=gpu)
            specs['UV2']['candidate'] = uv2_cand
            for model_name, spec in specs.items():
                if (task,int(outer_fold),model_name) in done:
                    record_event('model_skip_resume', task=task, outer_fold=outer_fold, model=model_name)
                    continue
                t0=time.time()
                record_event('model_start', task=task, outer_fold=outer_fold, model=model_name, kind=spec.get('kind'))
                stage('before_model', task=task, outer_fold=outer_fold, model=model_name)
                if model_name=='UV1':
                    stage('transition_mlp_to_uv1', task=task, outer_fold=outer_fold)
                if model_name=='UV2':
                    stage('transition_uv1_to_uv2', task=task, outer_fold=outer_fold)
                try:
                    res = fit_predict_one(task, model_name, spec, df_tr, df_te, gpu=gpu, return_model=True)
                    if len(res)==5:
                        pred, prob, thr, meta, fitted_model = res
                    else:
                        pred, prob, thr, meta = res; fitted_model=None
                    dt=time.time()-t0
                    meta['duration_sec']=dt
                    meta['outer_fold']=outer_fold
                    meta['selected_uv2']=uv2_cand['name'] if model_name=='UV2' else ''
                    recs=[]
                    for i, (_, row) in enumerate(df_te.iterrows()):
                        r={
                            'task':task,'model':model_name,'split':'outer_test','outer_fold':outer_fold,
                            'participant_id':int(row['participant_id']),'eye':row['eye'],'sphere_true':float(row['sphere']),
                            'y_true_cls':int(row['y_cls']),
                            'y_true': float(row['sphere']) if task=='reg' else int(row['y_cls']),
                            'y_pred': float(pred[i]) if task=='reg' else int(pred[i]),
                            'y_prob': float(prob[i]) if (prob is not None) else np.nan,
                            'threshold': float(thr) if thr is not None else np.nan,
                            'duration_sec_model':dt,
                            'gpu_used':meta.get('gpu_used',False),
                            'fallback':meta.get('fallback',False),
                            'selected_uv2':uv2_cand['name'] if model_name=='UV2' else ''
                        }
                        recs.append(r)
                    all_preds.extend(recs)
                    record_event('model_done', task=task, outer_fold=outer_fold, model=model_name, sec=round(dt,2), gpu=meta.get('gpu_used',False))
                    art_path=None
                    try:
                        art_dir = MODEL_DIR / f'fold{outer_fold}' / task
                        art_dir.mkdir(parents=True, exist_ok=True)
                        art_path = art_dir / f'{model_name}.joblib'
                        if fitted_model is not None:
                            payload = {'model_name':model_name,'task':task,'outer_fold':outer_fold,'seed':SEED,'cutoff':MYOPIA_CUTOFF,'feature_cols':FEATURE_COLS,'artifact_version':'v4'}
                            if isinstance(fitted_model, dict) and fitted_model.get('keras_model') is not None:
                                km = fitted_model.get('keras_model')
                                kpath = art_dir / f'{model_name}.keras'
                                km.save(kpath)
                                wrapper = {k:v for k,v in fitted_model.items() if k!='keras_model'}
                                if 'transform' in wrapper and hasattr(wrapper['transform'], 'get_state'):
                                    wrapper['preprocessor'] = wrapper['transform']
                                wrapper['keras_path']=str(kpath.name)
                                wrapper['keras_abs_path']=str(kpath)
                                payload['wrapper']=wrapper
                                joblib.dump(payload, art_path)
                            elif isinstance(fitted_model, dict):
                                payload['wrapper']=fitted_model
                                joblib.dump(payload, art_path)
                            else:
                                payload['model']=fitted_model
                                joblib.dump(payload, art_path)
                            meta['artifact_path']=str(art_path)
                            stage('artifact_saved', task=task, outer_fold=outer_fold, model=model_name, path=str(art_path))
                    except Exception as ae:
                        record_event('artifact_save_failed', task=task, outer_fold=outer_fold, model=model_name, error=str(ae), trace=traceback.format_exc()[-2000:])
                    stage('after_model', task=task, outer_fold=outer_fold, model=model_name, sec=round(dt,2))
                except Exception as e:
                    dt=time.time()-t0
                    err=traceback.format_exc()
                    failures.append({'task':task,'outer_fold':outer_fold,'model':model_name,'error':str(e),'trace':err})
                    record_event('model_failed', task=task, outer_fold=outer_fold, model=model_name, sec=round(dt,2), error=str(e), trace=traceback.format_exc()[-3000:])
                    stage('after_model_failed', task=task, outer_fold=outer_fold, model=model_name)
                    if model_name=='XGBoost' and gpu:
                        try:
                            record_event('gpu_fallback_attempt', task=task, outer_fold=outer_fold, model=model_name)
                            spec2 = copy.deepcopy(spec)
                            spec2['est'].set_params(device='cpu')
                            pred, prob, thr, meta2 = fit_predict_one(task, model_name, spec2, df_tr, df_te, gpu=False)
                            meta2['fallback']=True; meta2['duration_sec']=time.time()-t0; meta2['outer_fold']=outer_fold
                            for i, (_, row) in enumerate(df_te.iterrows()):
                                all_preds.append({
                                    'task':task,'model':model_name,'split':'outer_test','outer_fold':outer_fold,
                                    'participant_id':int(row['participant_id']),'eye':row['eye'],'sphere_true':float(row['sphere']),
                                    'y_true_cls':int(row['y_cls']),
                                    'y_true': float(row['sphere']) if task=='reg' else int(row['y_cls']),
                                    'y_pred': float(pred[i]) if task=='reg' else int(pred[i]),
                                    'y_prob': float(prob[i]) if (prob is not None) else np.nan,
                                    'threshold': float(thr) if thr is not None else np.nan,
                                    'duration_sec_model':meta2['duration_sec'],'gpu_used':False,'fallback':True,
                                    'selected_uv2':uv2_cand['name'] if model_name=='UV2' else ''
                                })
                            record_event('gpu_fallback_success', task=task, outer_fold=outer_fold, model=model_name)
                        except Exception as e2:
                            failures.append({'task':task,'outer_fold':outer_fold,'model':model_name+'_fallback','error':str(e2),'trace':traceback.format_exc()})
                            record_event('gpu_fallback_failed', task=task, outer_fold=outer_fold, model=model_name, error=str(e2))
            try:
                pd.DataFrame(all_preds).drop_duplicates(subset=['task','model','outer_fold','participant_id','eye']).to_csv(PRED_DIR/'outer_test_predictions_checkpoint.csv', index=False)
                pd.DataFrame(selection_log).drop_duplicates().to_csv(TABLE_DIR/'uv2_inner_selection_log_checkpoint.csv', index=False)
                (LOG_DIR/'failures_checkpoint.json').write_text(json.dumps(failures, indent=2, default=str), encoding='utf-8')
                (LOG_DIR/'gpu_events_checkpoint.json').write_text(json.dumps(GPU_LOG, indent=2, default=str), encoding='utf-8')
                (LOG_DIR/'run_checkpoint.log').write_text('\n'.join(RUN_LOG), encoding='utf-8')
            except Exception:
                pass
    pred_df=pd.DataFrame(all_preds)
    if not pred_df.empty:
        pred_df=pred_df.drop_duplicates(subset=['task','model','outer_fold','participant_id','eye'])
    sel_df=pd.DataFrame(selection_log)
    if not sel_df.empty:
        sel_df=sel_df.drop_duplicates(subset=['task','outer_fold'])
    return pred_df, sel_df, failures


def save_artifacts(pred_df, sel_df, failures):
    pred_df.to_csv(PRED_DIR/'outer_test_predictions_all.csv', index=False)
    sel_df.to_csv(TABLE_DIR/'uv2_inner_selection_log.csv', index=False)
    (LOG_DIR/'failures.json').write_text(json.dumps(failures, indent=2, default=str), encoding='utf-8')
    (LOG_DIR/'gpu_events.json').write_text(json.dumps(GPU_LOG, indent=2, default=str), encoding='utf-8')
    (LOG_DIR/'run.log').write_text('\n'.join(RUN_LOG), encoding='utf-8')

    stage('save_predictions_csv')
    # summaries
    summary_rows=[]
    for task in ['reg','cls']:
        tdf = pred_df[pred_df.task==task].copy()
        if tdf.empty: continue
        for model in sorted(tdf.model.unique()):
            mdf = tdf[tdf.model==model]
            for of in sorted(mdf.outer_fold.unique()):
                g = mdf[mdf.outer_fold==of]
                if task=='reg': m=reg_metrics(g.y_true,g.y_pred)
                else: m=cls_metrics(g.y_true,g.y_pred,g.y_prob)
                row={'task':task,'model':model,'outer_fold':int(of),'n':len(g),'n_participants':g.participant_id.nunique(),**m}
                summary_rows.append(row)
            # overall pooled outer-test
            if task=='reg': mo=reg_metrics(mdf.y_true,mdf.y_pred)
            else: mo=cls_metrics(mdf.y_true,mdf.y_pred,mdf.y_prob)
            summary_rows.append({'task':task,'model':model,'outer_fold':'pooled_outer_test','n':len(mdf),'n_participants':mdf.participant_id.nunique(),**mo})
    sum_df=pd.DataFrame(summary_rows)
    sum_df.to_csv(TABLE_DIR/'metrics_by_fold_and_pooled.csv', index=False)
    stage('save_metrics_by_fold')

    # fold mean/std
    agg_rows=[]
    for task in ['reg','cls']:
        tdf=sum_df[(sum_df.task==task)&(sum_df.outer_fold!='pooled_outer_test')]
        metric_cols=[c for c in tdf.columns if c not in ['task','model','outer_fold','n','n_participants','tn','fp','fn','tp']]
        for model,g in tdf.groupby('model'):
            row={'task':task,'model':model}
            for c in metric_cols:
                vals=pd.to_numeric(g[c],errors='coerce')
                row[f'{c}_fold_mean']=float(vals.mean())
                row[f'{c}_fold_std']=float(vals.std())
            agg_rows.append(row)
    agg_df=pd.DataFrame(agg_rows)
    agg_df.to_csv(TABLE_DIR/'metrics_fold_mean_std.csv', index=False)
    stage('save_metrics_fold_mean_std')

    # participant-level bootstrap CI for key metrics
    boot_rows=[]
    for task in ['reg','cls']:
        tdf=pred_df[pred_df.task==task]
        pt = participant_level_table(tdf, task)
        if pt is not None and not pt.empty:
            pt.to_csv(TABLE_DIR/f'participant_level_{task}.csv', index=False)
        else:
            pd.DataFrame().to_csv(TABLE_DIR/f'participant_level_{task}.csv', index=False)
        key_metrics = ['MAE','RMSE','R2','MedianAE','within_0.25D','within_0.50D'] if task=='reg' else ['Accuracy','Brier']
        if pt.empty or 'model' not in pt.columns or len(pt)==0:
            continue
        for model,g in pt.groupby('model'):
            for m in key_metrics:
                vals=pd.to_numeric(g[m],errors='coerce').dropna().values
                mean,lo,hi = bootstrap_ci(vals) if len(vals) else (np.nan,np.nan,np.nan)
                boot_rows.append({'task':task,'model':model,'metric':m,'participant_mean':mean,'ci95_lo':lo,'ci95_hi':hi,'n_participants':g.participant_id.nunique()})
    pd.DataFrame(boot_rows).to_csv(TABLE_DIR/'participant_bootstrap_ci.csv', index=False)

    # paired UV1 vs UV2
    paired_rows=[]
    for task in ['reg','cls']:
        pt_path = TABLE_DIR/f'participant_level_{task}.csv'
        if not pt_path.exists() or pt_path.stat().st_size==0:
            continue
        try:
            pt = pd.read_csv(pt_path)
        except pd.errors.EmptyDataError:
            continue
        if pt.empty or 'model' not in pt.columns:
            continue
        u1=pt[pt.model=='UV1'].set_index('participant_id')
        u2=pt[pt.model=='UV2'].set_index('participant_id')
        ids=sorted(set(u1.index)&set(u2.index))
        if not ids: continue
        metric = 'MAE' if task=='reg' else 'Accuracy'
        a=u1.loc[ids,metric].astype(float).values
        b=u2.loc[ids,metric].astype(float).values
        diff = a-b
        mean,lo,hi = bootstrap_ci(diff)
        try:
            from scipy.stats import wilcoxon
            stat,pv = wilcoxon(a,b,zero_method='wilcox',correction=False,alternative='two-sided')
        except Exception:
            stat,pv = np.nan,np.nan
        paired_rows.append({'task':task,'metric':metric,'n_participants':len(ids),'uv1_mean':float(np.mean(a)),'uv2_mean':float(np.mean(b)),'mean_diff_uv1_minus_uv2':mean,'ci95_lo':lo,'ci95_hi':hi,'wilcoxon_stat':stat,'wilcoxon_p':pv})
    pd.DataFrame(paired_rows).to_csv(TABLE_DIR/'paired_uv1_vs_uv2.csv', index=False)
    stage('save_paired_uv1_uv2')

    # model comparison tables
    for task in ['reg','cls']:
        t=agg_df[agg_df.task==task].copy()
        t.to_csv(TABLE_DIR/f'model_comparison_{task}.csv', index=False)
    return sum_df, agg_df

def write_manifest(pred_df, sel_df, failures):
    manifest={
        'timestamp':datetime.now().isoformat(),
        'seed':SEED,
        'myopia_cutoff':MYOPIA_CUTOFF,
        'n_outer':N_OUTER,'n_inner':N_INNER,
        'gpu':{'model':'RTX 4060 8GB','xgboost':'device=cuda,tree_method=hist','catboost':'task_type=GPU,devices=0 (if used by UV2 internal cat)','tf_mlp':'CPU','rf_lr':'CPU'},
        'files':{
            'predictions':'results/phase3_full_run1/predictions/outer_test_predictions_all.csv',
            'metrics_by_fold':'results/phase3_full_run1/tables/metrics_by_fold_and_pooled.csv',
            'metrics_fold_mean_std':'results/phase3_full_run1/tables/metrics_fold_mean_std.csv',
            'bootstrap':'results/phase3_full_run1/tables/participant_bootstrap_ci.csv',
            'paired':'results/phase3_full_run1/tables/paired_uv1_vs_uv2.csv',
            'selection':'results/phase3_full_run1/tables/uv2_inner_selection_log.csv',
            'failures':'results/phase3_full_run1/logs/failures.json',
            'gpu_log':'results/phase3_full_run1/logs/gpu_events.json',
            'run_log':'results/phase3_full_run1/logs/run.log',
        },
        'n_predictions':int(len(pred_df)),
        'n_failures':len(failures),
        'models':sorted(pred_df['model'].unique().tolist()) if not pred_df.empty else [],
        'tasks':sorted(pred_df['task'].unique().tolist()) if not pred_df.empty else [],
    }
    (OUT/'execution_manifest.json').write_text(json.dumps(manifest,indent=2,default=str),encoding='utf-8')


def main():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--tasks', default='reg,cls')
    parser.add_argument('--outer-folds', default='')
    parser.add_argument('--debug', action='store_true')
    parser.add_argument('--out-dir', default='')
    args=parser.parse_args()
    global OUT, PRED_DIR, MODEL_DIR, LOG_DIR, TABLE_DIR, CFG_DIR
    if args.out_dir:
        OUT = Path(args.out_dir)
        PRED_DIR=OUT/'predictions'; MODEL_DIR=OUT/'models'; LOG_DIR=OUT/'logs'; TABLE_DIR=OUT/'tables'; CFG_DIR=OUT/'config'
        for d in [PRED_DIR,MODEL_DIR,LOG_DIR,TABLE_DIR,CFG_DIR]: d.mkdir(parents=True, exist_ok=True)
    set_seeds(SEED)
    start_monitor(interval=15)
    record_event('run_start', seed=SEED, cutoff=MYOPIA_CUTOFF, debug=args.debug, tasks=args.tasks, outer_folds=args.outer_folds)
    t0=time.time()
    tasks=[t.strip() for t in args.tasks.split(',') if t.strip()]
    ofs=[int(x) for x in args.outer_folds.split(',') if x.strip()] if args.outer_folds else None
    try:
        pred_df, sel_df, failures = run_outer(tasks=tasks, outer_folds=ofs, debug_mode=args.debug)
    except Exception as e:
        record_event('fatal_error', error=str(e), trace=traceback.format_exc())
        (LOG_DIR/'fatal_traceback.txt').write_text(traceback.format_exc(), encoding='utf-8')
        (LOG_DIR/'thread_dump_fatal.txt').write_text(_thread_dump(), encoding='utf-8')
        stop_monitor()
        raise
    dt=time.time()-t0
    record_event('run_end', seconds=round(dt,2), n_rows=len(pred_df), n_failures=len(failures))
    stage('save_artifacts_start')
    try:
        sum_df, agg_df = save_artifacts(pred_df, sel_df, failures)
        stage('save_artifacts_done')
    except Exception as e:
        record_event('save_artifacts_failed', error=str(e), trace=traceback.format_exc())
        (LOG_DIR/'save_artifacts_traceback.txt').write_text(traceback.format_exc(), encoding='utf-8')
        stop_monitor()
        raise
    stage('write_manifest_start')
    write_manifest(pred_df, sel_df, failures)
    stage('write_manifest_done')
    stop_monitor()
    log(f'TOTAL_SECONDS {dt:.1f}')
    if not agg_df.empty:
        for task in ['reg','cls']:
            t=agg_df[agg_df.task==task]
            if t.empty: continue
            log(f'=== {task} fold mean/std ===')
            cols=[c for c in t.columns if c.endswith('_fold_mean')]
            for _,r in t.iterrows():
                msg=f"{r['model']}: " + ', '.join([f"{c.replace('_fold_mean','')}={r[c]:.4f}+/-{r.get(c.replace('_fold_mean','_fold_std'),np.nan):.4f}" for c in cols[:6]])
                log(msg)
    if failures:
        log(f'FAILURES {len(failures)}')
        for f in failures[:30]:
            log(f"FAIL {f['task']} {f['outer_fold']} {f['model']}: {f['error'][:300]}")

if __name__=='__main__':
    main()
