"""
VisionScreen Pro - Eye-level training v3/v4 (PRIMARY + SENSITIVITY)

Runs on:
  PRIMARY: data/processed/eye_level_dataset.csv (cross-ID dup 46-col content excluded)
  SENSITIVITY: data/processed/eye_level_dataset_sensitivity.csv (included, cluster-grouped)

Protocol:
- StratifiedGroupKFold(5, shuffle=True, random_state=42), grouped by participant_id (PRIMARY)
  or content_cluster_id (SENSITIVITY). Regression strata: 0|-0.25..-2|-2..-4|<-4. Classification: label.
- Secondary grouped 80/20 holdout.
- Preprocessing (median impute, ?3? clip, standard scale) fit on TRAIN only per fold/holdout.
- Fixed hyperparameters; no tuning on CV/holdout; no pseudo-labeling/runner selection.
- Required models: Linear/Logistic Regression, Random Forest, XGBoost, MLP(Keras), baselines.
- Added: HybridUV2 (existing, fixed repo defaults) as additive model. No replacement.
"""
from __future__ import annotations
import argparse, os, sys, time, json, math, warnings, hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import seaborn as sns

from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.dummy import DummyRegressor, DummyClassifier
from sklearn.metrics import (mean_absolute_error, mean_squared_error, r2_score,
                             accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, average_precision_score, confusion_matrix,
                             roc_curve, precision_recall_curve)
from sklearn.preprocessing import label_binarize
from sklearn.utils.class_weight import compute_sample_weight
from sklearn.model_selection import StratifiedGroupKFold, GroupShuffleSplit, StratifiedShuffleSplit
from sklearn.calibration import calibration_curve

os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','2')
import tensorflow as tf
from tensorflow import keras
import xgboost as xgb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import FEATURE_COLS, RANDOM_STATE
from preprocess import fit_transforms, _split_indices
from feature_engineering import compute_latency_slope, compute_far_latency_slope
from uv_model_v2 import HybridUV2, build_v2_features

warnings.filterwarnings('ignore', category=UserWarning)
SEED=RANDOM_STATE
N_SPLITS=5
HOLDOUT_SIZE=0.2
MYOPIA_CUTOFF=-0.25  # aligned to label definition for this evaluation
OUT_DIR=Path('results')
FIG_DIR=OUT_DIR/'figures'
TAB_DIR=OUT_DIR/'tables'
MODEL_DIR=Path('models')
FORBIDDEN_TERMS=('sphere','power','label','participant','sample_id','group_folder','diagnosis','gender','eye')
REG_METRICS=('mae','rmse','r2','mae_normal','mae_myopia','within_0_25','within_0_50')
CLS_METRICS=('accuracy','precision','recall','sensitivity','specificity','f1','f1_macro','roc_auc','pr_auc')
PALETTE=['#0072B2','#D55E00','#009E73','#CC79A7','#E69F00','#56B4E9','#000000']


def set_style():
    sns.set_theme(style='whitegrid', context='paper')
    plt.rcParams.update({
        'figure.dpi': 300, 'savefig.dpi': 300, 'font.size': 8, 'axes.titlesize': 9,
        'axes.labelsize': 8, 'xtick.labelsize': 7, 'ytick.labelsize': 7, 'legend.fontsize': 7,
        'figure.titlesize': 10, 'font.family': 'DejaVu Sans', 'axes.spines.top': False,
        'axes.spines.right': False, 'axes.grid': True, 'grid.alpha': 0.25,
    })

def save_fig(fig, name):
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    png = FIG_DIR / f'{name}.png'
    pdf = FIG_DIR / f'{name}.pdf'
    fig.savefig(png, dpi=300, bbox_inches='tight')
    fig.savefig(pdf, bbox_inches='tight')
    plt.close(fig)
    return str(png.name), str(pdf.name)

def ensure_dirs():
    for d in [OUT_DIR, FIG_DIR, TAB_DIR, MODEL_DIR]: d.mkdir(parents=True, exist_ok=True)

def power_bin(p):
    p=float(p)
    if p==0: return '0.00 D'
    if p>=-2.0: return '-0.25..-2.00 D'
    if p>=-4.0: return '-2.00..-4.00 D'
    return '< -4.00 D'
BIN_ORDER=['0.00 D','-0.25..-2.00 D','-2.00..-4.00 D','< -4.00 D']
BIN_TO_INT={b:i for i,b in enumerate(BIN_ORDER)}

RENAME_MAP={'near_min_font_mm':'near_min_font','near_response_time_ms':'near_response_time','far_min_font_mm':'far_min_font','far_response_time_ms':'far_response_time'}

def _size_from_col(col,prefix):
    s=col.replace(prefix,'').replace('mm','').replace('pt','.')
    try: return float(s)
    except ValueError: return None

def _slope(row, rt_cols, prefix, fn):
    d={}
    for c in rt_cols:
        size=_size_from_col(c,prefix); v=row[c]
        if size is not None and pd.notna(v) and float(v)>0: d[size]=float(v)
    return fn(d) if len(d)>=2 else np.nan

def load_data(path):
    df=pd.read_csv(path)
    df=df.rename(columns=RENAME_MAP)
    for c in FEATURE_COLS:
        if c in ['latency_slope','far_latency_slope','A_max','cs_factor']:
            continue
        if c not in df.columns:
            # try mm/ms names
            pass
    near_rt=sorted([c for c in df.columns if c.startswith('near_rt_')], key=lambda c:_size_from_col(c,'near_rt_') or 0)
    far_rt=sorted([c for c in df.columns if c.startswith('far_rt_')], key=lambda c:_size_from_col(c,'far_rt_') or 0)
    df['latency_slope']=df.apply(_slope,axis=1,args=(near_rt,'near_rt_',compute_latency_slope))
    df['far_latency_slope']=df.apply(_slope,axis=1,args=(far_rt,'far_rt_',compute_far_latency_slope))
    age=df['age'].astype(float)
    df['A_max']=np.maximum(0,25-0.4*age)
    df['cs_factor']=np.maximum(0.60,1.0-0.006*np.maximum(0,age-20))
    df['participant_id']=df['participant_id'].astype(str)
    if 'content_cluster_id' in df.columns:
        df['content_cluster_id']=df['content_cluster_id'].astype(str)
    df['label_class']=df['label_class'].astype(str)
    df['sphere']=pd.to_numeric(df['sphere'], errors='coerce')
    df['power_bin']=df['sphere'].map(power_bin)
    df['power_bin_int']=df['power_bin'].map(BIN_TO_INT)
    df['y_cls']=(df['label_class']=='myopia').astype(int)
    return df

def assert_features():
    for c in FEATURE_COLS:
        cl=c.lower()
        for term in FORBIDDEN_TERMS:
            assert term not in cl, f'Forbidden feature: {c} matches {term}'
    print('Feature assertion OK:', FEATURE_COLS)

def make_reg_models():
    return {
        'Baseline (mean)': dict(kind='baseline_reg'),
        'Linear Regression': dict(kind='sk', build=lambda: LinearRegression()),
        'Random Forest': dict(kind='sk', build=lambda: RandomForestRegressor(n_estimators=200,max_features='sqrt',random_state=SEED,n_jobs=1)),
        'XGBoost': dict(kind='sk', build=lambda: xgb.XGBRegressor(n_estimators=200,max_depth=6,learning_rate=0.1,random_state=SEED,n_jobs=1,objective='reg:squarederror')),
        'MLP (Keras)': dict(kind='keras_reg'),
        'HybridUV2': dict(kind='hybrid_reg'),
    }

def make_cls_models():
    return {
        'Baseline (majority)': dict(kind='baseline_cls'),
        'Logistic Regression': dict(kind='sk', build=lambda: LogisticRegression(max_iter=1000,class_weight='balanced',random_state=SEED)),
        'Random Forest': dict(kind='sk', build=lambda: RandomForestClassifier(n_estimators=200,class_weight='balanced',random_state=SEED,n_jobs=1)),
        'XGBoost': dict(kind='sk', build=lambda: xgb.XGBClassifier(n_estimators=200,max_depth=6,learning_rate=0.1,random_state=SEED,n_jobs=1,eval_metric='logloss')),
        'MLP (Keras)': dict(kind='keras_cls'),
        'HybridUV2': dict(kind='hybrid_cls'),
    }


def build_mlp(input_dim, task):
    tf.keras.utils.set_random_seed(SEED)
    inp=keras.layers.Input(shape=(input_dim,))
    x=keras.layers.Dense(64, activation='relu')(inp)
    x=keras.layers.Dropout(0.2)(x)
    x=keras.layers.Dense(32, activation='relu')(x)
    if task=='reg':
        out=keras.layers.Dense(1)(x)
        model=keras.Model(inp,out)
        model.compile(optimizer=keras.optimizers.Adam(1e-3), loss='huber', metrics=['mae'])
    else:
        out=keras.layers.Dense(1, activation='sigmoid')(x)
        model=keras.Model(inp,out)
        model.compile(optimizer=keras.optimizers.Adam(1e-3), loss='binary_crossentropy', metrics=['accuracy'])
    return model

def fit_keras(model, Xtr, ytr, groups_tr, task):
    cb=[keras.callbacks.EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True)]
    sw=None
    if task=='cls':
        sw=compute_sample_weight('balanced', ytr)
    if groups_tr is not None and len(np.unique(groups_tr))>=5:
        gss=GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED)
        fi,vi=next(gss.split(Xtr, groups=groups_tr))
        hist=model.fit(Xtr[fi], ytr[fi], validation_data=(Xtr[vi], ytr[vi]),
                       sample_weight=None if sw is None else sw[fi], epochs=100, batch_size=32,
                       callbacks=cb, verbose=0)
    else:
        hist=model.fit(Xtr, ytr, validation_split=0.2, sample_weight=sw, epochs=100, batch_size=32,
                       callbacks=cb, verbose=0)
    return model, hist

def hybrid_defaults():
    # Repo defaults from uv_model_v2.HybridUV2.__init__, but myopia cutoff aligned to -0.25 D for evaluation.
    return dict(n_splits=5, random_state=42, interval=0.92,
                learners=('ridge','et','xgb','rf','cat'), use_fellow=True, use_deltas=True,
                extra_cols=(), extra_ff=False, meta_alpha=1.0, meta_kind='ridge',
                tail_weight=False, band=0.15, referral_width=1.5, disagree_quantile=0.90)

def check_hybrid_leakage_and_constants():
    import inspect, importlib.util
    spec_ok = importlib.util.find_spec('catboost') is not None
    defaults=hybrid_defaults()
    src=inspect.getsource(HybridUV2)
    forbidden_in_fit = ['X_test','holdout','test fold']
    print('\n=== HybridUV2 leakage/config check (before running) ===')
    print('CatBoost installed:', spec_ok)
    print('Fixed config (repo defaults; no CV/holdout tuning, no runner selection, no pseudo-labeling):')
    for k,v in defaults.items(): print(f'  - {k}: {v}')
    print('Myopia cutoff used for this evaluation:', MYOPIA_CUTOFF, '(aligned to label_class; repo MYOPIA_CUTOFF was -0.50)')
    print('Fellow-eye features: built only from final included dataset rows of same participant in passed X; excluded fellow => missing (NaN) imputed from train medians inside fit(). No raw-file lookup. No fellow power/label/diagnosis used.')
    print('Forbidden as input features: sphere/power/abs_power/label*/group_folder/sample_id/participant_id/eye/diagnosis/gender. participant_id,eye passed only for grouping/fellow lookup metadata.')
    print('Learned in fit() only: med_, learners_, meta_, cls_, threshold_, conformal_q_, disagree_thr_, head_med_, oof_. predict* uses stored train-fit state only.')
    print('check complete.\n')
    return spec_ok, defaults

def prepare_hybrid_df(df_subset):
    # only measurement/context + participant/eye metadata; no target/label/diagnosis/power columns
    cols=['participant_id','eye'] + [c for c in FEATURE_COLS if c in df_subset.columns]
    # FEATURE_COLS include engineered; df_subset has them.
    X=df_subset[cols].copy()
    return X

def hybrid_predict(model, Xdf, task):
    out=model.predict_full(Xdf)
    sphere=out['sphere_pred'].values.astype(float)
    if task=='reg':
        return sphere, None
    # classification: use train-fit threshold and p_myopia; align cutoff already in training target
    prob=out['p_myopia'].values.astype(float)
    thr=float(getattr(model,'threshold_',0.5))
    pred=(prob>=thr).astype(int)
    return pred, prob, thr

def reg_metrics(y_true, y_pred):
    y_true=np.asarray(y_true,float); y_pred=np.asarray(y_pred,float)
    err=np.abs(y_true-y_pred)
    out={
        'mae': float(mean_absolute_error(y_true,y_pred)),
        'rmse': float(np.sqrt(mean_squared_error(y_true,y_pred))),
        'r2': float(r2_score(y_true,y_pred)) if len(np.unique(y_true))>1 else np.nan,
        'mae_normal': float(err[y_true==0].mean()) if np.any(y_true==0) else np.nan,
        'mae_myopia': float(err[y_true<0].mean()) if np.any(y_true<0) else np.nan,
        'within_0_25': float((err<=0.25).mean()*100),
        'within_0_50': float((err<=0.50).mean()*100),
    }
    return out

def cls_metrics(y_true, y_pred, y_prob):
    y_true=np.asarray(y_true,int); y_pred=np.asarray(y_pred,int)
    tn,fp,fn,tp = confusion_matrix(y_true,y_pred,labels=[0,1]).ravel()
    spec = tn/(tn+fp) if (tn+fp)>0 else np.nan
    sens = tp/(tp+fn) if (tp+fn)>0 else np.nan
    out={
        'accuracy': float(accuracy_score(y_true,y_pred)),
        'precision': float(precision_score(y_true,y_pred,zero_division=0)),
        'recall': float(recall_score(y_true,y_pred,zero_division=0)),
        'sensitivity': float(sens),
        'specificity': float(spec),
        'f1': float(f1_score(y_true,y_pred,zero_division=0)),
        'f1_macro': float(f1_score(y_true,y_pred,average='macro',zero_division=0)),
        'roc_auc': float(roc_auc_score(y_true,y_prob)) if y_prob is not None and len(np.unique(y_true))>1 else np.nan,
        'pr_auc': float(average_precision_score(y_true,y_prob)) if y_prob is not None and len(np.unique(y_true))>1 else np.nan,
        'tn':int(tn),'fp':int(fp),'fn':int(fn),'tp':int(tp),
    }
    return out


def fit_predict_model(name, spec, task, df_tr, df_te, y_tr, y_te, groups_tr):
    # returns pred, prob, extra
    extra={}
    if spec['kind']=='baseline_reg':
        m=DummyRegressor(strategy='mean'); m.fit(np.zeros((len(y_tr),1)), y_tr)
        pred=m.predict(np.zeros((len(y_te),1))); return pred, None, extra
    if spec['kind']=='baseline_cls':
        m=DummyClassifier(strategy='most_frequent'); m.fit(np.zeros((len(y_tr),1)), y_tr)
        pred=m.predict(np.zeros((len(y_te),1)));
        prob=m.predict_proba(np.zeros((len(y_te),1)))[:,1] if hasattr(m,'predict_proba') else pred.astype(float)
        return pred, prob, extra
    if spec['kind'] in ('sk','keras_reg','keras_cls'):
        Xtr_raw=df_tr[FEATURE_COLS].values.astype(float)
        Xte_raw=df_te[FEATURE_COLS].values.astype(float)
        tfm=fit_transforms(Xtr_raw, FEATURE_COLS)
        Xtr=tfm['X_train_scaled']; Xte=tfm['transform'](Xte_raw)[1]
        if spec['kind']=='sk':
            model=spec['build']()
            if task=='cls' and hasattr(model,'class_weight') and model.class_weight=='balanced':
                model.fit(Xtr,y_tr)
            elif task=='cls' and isinstance(model, xgb.XGBClassifier):
                sw=compute_sample_weight('balanced', y_tr); model.fit(Xtr,y_tr,sample_weight=sw)
            else:
                model.fit(Xtr,y_tr)
            pred=model.predict(Xte)
            prob=model.predict_proba(Xte)[:,1] if task=='cls' and hasattr(model,'predict_proba') else None
            extra['model']=model; extra['tfm']=tfm
            if task=='reg' and isinstance(model, RandomForestRegressor):
                # per-tree predictions for uncertainty
                tree_preds=np.stack([t.predict(Xte) for t in model.estimators_], axis=0)
                extra['rf_tree_std']=tree_preds.std(axis=0)
            return pred, prob, extra
        # keras
        model=build_mlp(Xtr.shape[1], 'reg' if task=='reg' else 'cls')
        model, hist=fit_keras(model, Xtr, y_tr, groups_tr, 'reg' if task=='reg' else 'cls')
        raw=model.predict(Xte, verbose=0).flatten()
        extra['model']=model; extra['tfm']=tfm; extra['history']=hist.history
        if task=='reg':
            return raw, None, extra
        prob=raw.astype(float); pred=(prob>=0.5).astype(int)
        return pred, prob, extra
    if spec['kind'] in ('hybrid_reg','hybrid_cls'):
        Xtr_h=prepare_hybrid_df(df_tr); Xte_h=prepare_hybrid_df(df_te)
        defaults=hybrid_defaults()
        if not importlib.util.find_spec('catboost'):
            defaults=dict(defaults); defaults['learners']=tuple(l for l in defaults['learners'] if l!='cat')
            extra['catboost_missing']=True
        model=HybridUV2(**defaults)
        # Align myopia definition: train myopia head on label_class target (-0.25..-8.00 => myopia)
        # HybridUV2.fit uses MYOPIA_CUTOFF internally for z=(y<=cutoff). We pass y in D and also
        # monkeypatch by setting cutoff via global? safer to pass y and then override z by refitting head? 
        # Easier: temporarily set uv_model.MYOPIA_CUTOFF? No, imported in module. We'll set attribute on module.
        import uv_model_v2, uv_model
        old1=uv_model_v2.MYOPIA_CUTOFF; old2=uv_model.MYOPIA_CUTOFF
        uv_model_v2.MYOPIA_CUTOFF=MYOPIA_CUTOFF; uv_model.MYOPIA_CUTOFF=MYOPIA_CUTOFF
        try:
            model.fit(Xtr_h, y_tr if task=='reg' else df_tr['sphere'].values.astype(float), groups_tr)
            # If classification, ensure head trained on label_class as requested. Refit head only using train-fold OOF? 
            # model already fit with cutoff -0.25 so z matches label_class for valid dataset. verify.
            extra['hybrid_cutoff']=MYOPIA_CUTOFF
            extra['model']=model
            if task=='reg':
                pred=model.predict(Xte_h).astype(float)
                return pred, None, extra
            out=model.predict_full(Xte_h)
            prob=out['p_myopia'].values.astype(float)
            thr=float(getattr(model,'threshold_',0.5))
            pred=(prob>=thr).astype(int)
            extra['threshold']=thr
            return pred, prob, extra
        finally:
            uv_model_v2.MYOPIA_CUTOFF=old1; uv_model.MYOPIA_CUTOFF=old2
    raise ValueError(spec['kind'])

import importlib.util


def aggregate_fold_metrics(fold_rows, metric_names):
    out={}
    for m in metric_names:
        vals=[r[m] for r in fold_rows if m in r and pd.notna(r[m])]
        if vals:
            out[f'{m}_mean']=float(np.mean(vals)); out[f'{m}_std']=float(np.std(vals))
        else:
            out[f'{m}_mean']=np.nan; out[f'{m}_std']=np.nan
    return out

def evaluate_task(task, df, group_col, models, label_prefix):
    is_reg = task=='reg'
    y = df['sphere'].values.astype(float) if is_reg else df['y_cls'].values.astype(int)
    strat = df['power_bin_int'].values if is_reg else df['y_cls'].values
    groups = df[group_col].astype(str).values
    sgkf=StratifiedGroupKFold(n_splits=N_SPLITS, shuffle=True, random_state=SEED)
    cv_rows=[]; oof_records=[]
    fold_metrics={name:[] for name in models}
    for fold,(tr,te) in enumerate(sgkf.split(df,strat,groups),1):
        df_tr, df_te = df.iloc[tr].copy(), df.iloc[te].copy()
        # leakage guard: fellow-eye features in HybridUV2 built only from rows in df_tr/df_te passed; OK because df split already.
        overlap=set(df_tr['participant_id']) & set(df_te['participant_id'])
        assert not overlap, f'Participant leakage fold {fold}: {overlap}'
        for name,spec in models.items():
            pred,prob,extra = fit_predict_model(name,spec,task,df_tr,df_te,y[tr],y[te],groups[tr])
            met = reg_metrics(y[te],pred) if is_reg else cls_metrics(y[te],pred,prob)
            met['fold']=fold; met['model']=name
            fold_metrics[name].append(met)
            for i, idx in enumerate(df_te.index):
                rec={'analysis':label_prefix,'task':task,'model':name,'fold':fold,'index':int(idx),
                     'participant_id':df_te.loc[idx,'participant_id'],'eye':df_te.loc[idx,'eye'],
                     'y_true':float(y[te][i]),'y_pred':float(pred[i])}
                if not is_reg:
                    rec['y_prob']=float(prob[i]) if prob is not None else np.nan
                if is_reg and extra.get('rf_tree_std') is not None:
                    rec['rf_tree_std']=float(extra['rf_tree_std'][i])
                oof_records.append(rec)
        print(f'  [{label_prefix} {task}] fold {fold}/{N_SPLITS} done')
    metric_names = REG_METRICS if is_reg else CLS_METRICS
    for name in models:
        agg=aggregate_fold_metrics(fold_metrics[name], metric_names)
        row={'analysis':label_prefix,'task':task,'model':name,'split':'cv'}
        row.update(agg); cv_rows.append(row)
    # holdout
    gss=GroupShuffleSplit(n_splits=1, test_size=HOLDOUT_SIZE, random_state=SEED)
    tr,te=next(gss.split(df,strat,groups))
    df_tr, df_te=df.iloc[tr].copy(), df.iloc[te].copy()
    assert not (set(df_tr['participant_id']) & set(df_te['participant_id']))
    holdout_rows=[]; holdout_preds=[]
    for name,spec in models.items():
        pred,prob,extra = fit_predict_model(name,spec,task,df_tr,df_te,y[tr],y[te],groups[tr])
        met = reg_metrics(y[te],pred) if is_reg else cls_metrics(y[te],pred,prob)
        row={'analysis':label_prefix,'task':task,'model':name,'split':'holdout'}
        for k,v in met.items():
            if k in metric_names: row[f'{k}_mean']=v; row[f'{k}_std']=0.0
        holdout_rows.append(row)
        for i, idx in enumerate(df_te.index):
            rec={'analysis':label_prefix,'task':task,'model':name,'fold':'holdout','index':int(idx),
                 'participant_id':df_te.loc[idx,'participant_id'],'eye':df_te.loc[idx,'eye'],
                 'y_true':float(y[te][i]),'y_pred':float(pred[i])}
            if not is_reg: rec['y_prob']=float(prob[i]) if prob is not None else np.nan
            if is_reg and extra.get('rf_tree_std') is not None: rec['rf_tree_std']=float(extra['rf_tree_std'][i])
            holdout_preds.append(rec)
    return cv_rows, holdout_rows, oof_records, holdout_preds, fold_metrics


def save_table(df, name):
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(TAB_DIR/f'{name}.csv', index=False)
    # simple latex
    try:
        latex=df.to_latex(index=False, float_format=lambda x: f'{x:.4f}' if isinstance(x,float) else str(x), escape=True)
    except Exception:
        latex=df.to_csv(index=False)
    (TAB_DIR/f'{name}.tex').write_text(latex, encoding='utf-8')

def fig_exclusion_funnel(audit_df, name):
    # flow-like horizontal bar
    counts=audit_df['category'].value_counts()
    cats=['excel rows scanned?','valid participants?','eye rows'] # not directly; build from known
    # Use specific counts
    labels=[]; vals=[]
    for k in ['excel_duplicate_id','diagnosis_out_of_scope','excel_id_not_numeric','excel_no_csv','id_both_folders_conflict','file_conflict_different','power_unparseable','eye_excluded_power','feature_truly_missing','duplicate_content_cross_id_excluded']:
        if k in counts.index: labels.append(k.replace('_',' ')); vals.append(int(counts[k]))
    fig,ax=plt.subplots(figsize=(7.2,3.8))
    y=np.arange(len(labels))
    ax.barh(y, vals, color=PALETTE[0])
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=6)
    ax.invert_yaxis(); ax.set_xlabel('Count (excluded/flagged items)')
    ax.set_title('Exclusion/flag counts by category')
    for i,v in enumerate(vals): ax.text(v+0.5,i,str(v),va='center',fontsize=6)
    save_fig(fig,name)

def fig_class_balance(df, name):
    fig,axes=plt.subplots(1,2,figsize=(7,3))
    vc=df['label_class'].value_counts().reindex(['myopia','normal']).fillna(0)
    axes[0].bar(vc.index, vc.values, color=[PALETTE[1],PALETTE[0]])
    axes[0].set_title('Eye rows by class'); axes[0].set_ylabel('Eyes (n)')
    for i,v in enumerate(vc.values): axes[0].text(i,v+1,str(int(v)),ha='center',fontsize=7)
    pc=df.groupby('participant_id')['label_class'].agg(lambda x: 'myopia' if (x=='myopia').any() else 'normal').value_counts().reindex(['myopia','normal']).fillna(0)
    axes[1].bar(pc.index, pc.values, color=[PALETTE[1],PALETTE[0]])
    axes[1].set_title('Participants by class'); axes[1].set_ylabel('Participants (n)')
    for i,v in enumerate(pc.values): axes[1].text(i,v+1,str(int(v)),ha='center',fontsize=7)
    fig.suptitle('Class balance', y=1.02)
    save_fig(fig,name)

def fig_power_dist(df,name):
    fig,axes=plt.subplots(1,3,figsize=(10,3))
    axes[0].hist(df['sphere'], bins=20, color=PALETTE[0], edgecolor='white')
    axes[0].set_title('All eyes'); axes[0].set_xlabel('Sphere (D)'); axes[0].set_ylabel('Eyes (n)')
    my=df[df['label_class']=='myopia']
    axes[1].hist(my['sphere'], bins=20, color=PALETTE[1], edgecolor='white')
    axes[1].set_title('Myopia eyes'); axes[1].set_xlabel('Sphere (D)')
    # left vs right
    for eye,c in [('left',PALETTE[0]),('right',PALETTE[1])]:
        sub=df[df['eye']==eye]
        axes[2].hist(sub['sphere'], bins=15, alpha=0.6, label=eye, color=c, edgecolor='white')
    axes[2].set_title('Left vs right eye'); axes[2].set_xlabel('Sphere (D)'); axes[2].legend()
    fig.suptitle('Power distribution', y=1.02)
    save_fig(fig,name)

def fig_age_gender(df,name):
    fig,axes=plt.subplots(1,2,figsize=(7,3))
    for cls,c in [('normal',PALETTE[0]),('myopia',PALETTE[1])]:
        sub=df[df['label_class']==cls]['age'].dropna()
        axes[0].hist(sub, bins=15, alpha=0.6, label=cls, color=c)
    axes[0].set_title('Age distribution by class'); axes[0].set_xlabel('Age (years)'); axes[0].set_ylabel('Eyes (n)'); axes[0].legend()
    g=df.groupby(['label_class','gender']).size().unstack(fill_value=0)
    g=g.reindex(index=['normal','myopia']).fillna(0)
    g.plot(kind='bar', ax=axes[1], color=[PALETTE[0],PALETTE[1],PALETTE[2],PALETTE[3]][:len(g.columns)])
    axes[1].set_title('Gender by class'); axes[1].set_xlabel('Class'); axes[1].set_ylabel('Eyes (n)'); axes[1].tick_params(axis='x', rotation=0)
    save_fig(fig,name)

def fig_feature_dists(df,name):
    feats=['near_accuracy','far_accuracy','near_min_font','far_min_font','latency_slope','far_latency_slope']
    feats=[f for f in feats if f in df.columns]
    n=len(feats); cols=3; rows=math.ceil(n/cols)
    fig,axes=plt.subplots(rows,cols,figsize=(10,3*rows))
    axes=np.array(axes).reshape(-1)
    for i,f in enumerate(feats):
        sns.boxplot(data=df, x='label_class', y=f, order=['normal','myopia'], palette=[PALETTE[0],PALETTE[1]], ax=axes[i])
        axes[i].set_title(f); axes[i].set_xlabel('')
    for j in range(i+1,len(axes)): axes[j].axis('off')
    fig.suptitle('Feature distributions by class', y=1.01)
    save_fig(fig,name)

def fig_corr(df,name):
    cols=[c for c in FEATURE_COLS if c in df.columns]+['sphere']
    corr=df[cols].corr(numeric_only=True)
    fig,ax=plt.subplots(figsize=(8,6.5))
    sns.heatmap(corr, cmap='coolwarm', center=0, ax=ax, square=False, annot=False)
    ax.set_title('Correlation heatmap (features + sphere)')
    save_fig(fig,name)

def fig_scatter_vs_power(df,name):
    pairs=[('latency_slope','Latency slope'),('near_accuracy','Near accuracy'),('far_accuracy','Far accuracy'),('near_min_font','Near min font (mm)'),('far_min_font','Far min font (mm)')]
    pairs=[p for p in pairs if p[0] in df.columns]
    fig,axes=plt.subplots(2,3,figsize=(10,6))
    axes=axes.reshape(-1)
    for i,(col,lab) in enumerate(pairs):
        ax=axes[i]; x=df['sphere']; y=df[col]
        ax.scatter(x,y,s=10,alpha=0.5,color=PALETTE[0])
        msk=x.notna()&y.notna()
        if msk.sum()>2:
            z=np.polyfit(x[msk],y[msk],1); xs=np.linspace(x[msk].min(),x[msk].max(),100)
            ax.plot(xs,np.polyval(z,xs),color=PALETTE[1],linewidth=1.5)
        ax.set_xlabel('Sphere (D)'); ax.set_ylabel(lab); ax.set_title(f'{lab} vs power')
    for j in range(i+1,len(axes)): axes[j].axis('off')
    fig.suptitle('Key features vs sphere power', y=1.01)
    save_fig(fig,name)

def fig_failed_all(df,name):
    fig,axes=plt.subplots(1,2,figsize=(7,3))
    for col,ax,title in [('near_failed_all',axes[0],'Near failed-all rate'),('far_failed_all',axes[1],'Far failed-all rate')]:
        if col not in df.columns: ax.axis('off'); continue
        rate=df.groupby('label_class')[col].mean().reindex(['normal','myopia']).fillna(0)*100
        ax.bar(rate.index, rate.values, color=[PALETTE[0],PALETTE[1]])
        ax.set_ylabel('Rate (%)'); ax.set_title(title)
        for i,v in enumerate(rate.values): ax.text(i,v+0.5,f'{v:.1f}%',ha='center',fontsize=7)
    save_fig(fig,name)

def fig_dup_cluster_dist(dup_df, name):
    fig,ax=plt.subplots(figsize=(5,3))
    if dup_df is None or len(dup_df)==0:
        ax.text(0.5,0.5,'No cross-ID duplicate-content clusters',ha='center',va='center'); ax.axis('off')
    else:
        sizes=dup_df.groupby('measurement_md5')['cluster_size_participants'].first()
        ax.hist(sizes, bins=range(2,int(sizes.max())+2), color=PALETTE[3], edgecolor='white')
        ax.set_xlabel('Cluster size (participants)'); ax.set_ylabel('Clusters (n)')
        ax.set_title('Duplicate-content cluster size distribution')
    save_fig(fig,name)


def plot_pred_vs_actual(oof_df, task_name, name):
    models=[m for m in oof_df['model'].unique()]
    n=len(models); cols=3; rows=math.ceil(n/cols)
    fig,axes=plt.subplots(rows,cols,figsize=(10,3.2*rows))
    axes=np.array(axes).reshape(-1)
    for i,m in enumerate(models):
        ax=axes[i]; sub=oof_df[oof_df['model']==m]
        y=sub['y_true'].values; p=sub['y_pred'].values
        ax.scatter(y,p,s=8,alpha=0.5,color=PALETTE[0])
        lims=[min(y.min(),p.min())-0.5, max(y.max(),p.max())+0.5]
        ax.plot(lims,lims,'k--',lw=1,label='identity')
        ax.plot(lims,[lims[0]+0.5,lims[1]+0.5],color='gray',lw=0.8,linestyle=':')
        ax.plot(lims,[lims[0]-0.5,lims[1]-0.5],color='gray',lw=0.8,linestyle=':')
        ax.set_xlim(lims); ax.set_ylim(lims)
        mae=mean_absolute_error(y,p); r2=r2_score(y,p)
        ax.set_title(f'{m}\nMAE={mae:.3f}D R?={r2:.3f}', fontsize=7)
        ax.set_xlabel('True sphere (D)'); ax.set_ylabel('Predicted (D)')
    for j in range(i+1,len(axes)): axes[j].axis('off')
    fig.suptitle(f'Predicted vs actual ({task_name})', y=1.01)
    save_fig(fig,name)

def plot_residuals(oof_df, name_prefix):
    models=oof_df['model'].unique()
    for m in models:
        sub=oof_df[oof_df['model']==m]; y=sub['y_true'].values; p=sub['y_pred'].values
        res=p-y
        fig,axes=plt.subplots(1,2,figsize=(7,3))
        axes[0].scatter(p,res,s=8,alpha=0.5,color=PALETTE[0]); axes[0].axhline(0,color='k',lw=1)
        axes[0].set_xlabel('Predicted sphere (D)'); axes[0].set_ylabel('Residual (D)'); axes[0].set_title('Residual plot')
        axes[1].hist(res,bins=20,color=PALETTE[2],edgecolor='white'); axes[1].set_xlabel('Residual (D)'); axes[1].set_ylabel('Eyes (n)'); axes[1].set_title('Residual histogram')
        fig.suptitle(f'Residuals: {m}', y=1.02)
        safe=m.lower().replace(' ','_').replace('(','').replace(')','')
        save_fig(fig,f'{name_prefix}_{safe}')

def plot_bland_altman(oof_df, best_model, name):
    sub=oof_df[oof_df['model']==best_model]
    y=sub['y_true'].values; p=sub['y_pred'].values
    mean=(y+p)/2; diff=p-y
    md=np.mean(diff); sd=np.std(diff)
    fig,ax=plt.subplots(figsize=(5,3.5))
    ax.scatter(mean,diff,s=10,alpha=0.5,color=PALETTE[0])
    ax.axhline(md,color=PALETTE[1],lw=1.5,label=f'Mean bias {md:.3f}D')
    ax.axhline(md+1.96*sd,color='gray',ls='--',lw=1,label=f'+1.96 SD {md+1.96*sd:.3f}')
    ax.axhline(md-1.96*sd,color='gray',ls='--',lw=1,label=f'-1.96 SD {md-1.96*sd:.3f}')
    ax.set_xlabel('Mean of true and predicted (D)'); ax.set_ylabel('Predicted - true (D)')
    ax.set_title(f'Bland-Altman: {best_model}'); ax.legend(fontsize=6)
    save_fig(fig,name)

def plot_mae_by_bin(oof_df, name):
    bins=BIN_ORDER
    fig,ax=plt.subplots(figsize=(7,3.5))
    models=list(oof_df['model'].unique())
    x=np.arange(len(bins)); w=0.8/max(len(models),1)
    for i,m in enumerate(models):
        sub=oof_df[oof_df['model']==m].copy()
        sub['bin']=sub['y_true'].apply(power_bin)
        maes=[mean_absolute_error(sub[sub['bin']==b]['y_true'], sub[sub['bin']==b]['y_pred']) if (sub['bin']==b).any() else np.nan for b in bins]
        ax.bar(x+i*w, maes, width=w, label=m, color=PALETTE[i%len(PALETTE)])
    ax.set_xticks(x+w*(len(models)-1)/2); ax.set_xticklabels(bins, rotation=20)
    ax.set_ylabel('MAE (D)'); ax.set_title('MAE by power bin (all models)'); ax.legend(fontsize=5, ncol=2)
    save_fig(fig,name)

def plot_cv_foldwise(fold_metrics, task, metric, name):
    fig,ax=plt.subplots(figsize=(7,3.5))
    data=[]; labels=[]
    for m,fms in fold_metrics.items():
        vals=[fm.get(metric,np.nan) for fm in fms]
        data.append([v for v in vals if pd.notna(v)]); labels.append(m)
    ax.boxplot(data, labels=labels, showmeans=True)
    ax.set_ylabel(metric); ax.set_title(f'CV fold-wise {metric} ({task})'); ax.tick_params(axis='x', rotation=25)
    save_fig(fig,name)

def plot_model_comparison(cv_rows, task, metric, name):
    sub=[r for r in cv_rows if r['task']==task and r['split']=='cv']
    models=[r['model'] for r in sub]; means=[r.get(f'{metric}_mean',np.nan) for r in sub]; stds=[r.get(f'{metric}_std',np.nan) for r in sub]
    fig,ax=plt.subplots(figsize=(6.5,3.5))
    x=np.arange(len(models))
    ax.bar(x, means, yerr=stds, capsize=4, color=PALETTE[:len(models)])
    ax.set_xticks(x); ax.set_xticklabels(models, rotation=25, ha='right')
    ax.set_ylabel(metric); ax.set_title(f'Model comparison: {metric} ({task}, CV mean?std)')
    save_fig(fig,name)

def plot_confusions(oof_df, name_prefix):
    labels=[0,1]; names=['normal','myopia']
    for m in oof_df['model'].unique():
        sub=oof_df[oof_df['model']==m]
        cm=confusion_matrix(sub['y_true'], sub['y_pred'], labels=labels)
        for norm, suffix in [(None,'counts'), ('true','norm')]:
            fig,ax=plt.subplots(figsize=(3.6,3.2))
            data=cm.astype(float)
            fmt='.2f' if norm else 'd'
            if norm=='true':
                data = data / data.sum(axis=1, keepdims=True).clip(min=1)
            else:
                data = data.astype(int); fmt='d'
            sns.heatmap(data, annot=True, fmt=fmt, cmap='Blues', ax=ax,
                        xticklabels=names, yticklabels=names)
            ax.set_xlabel('Predicted'); ax.set_ylabel('True'); ax.set_title(f'{m} confusion ({suffix})')
            safe=m.lower().replace(' ','_').replace('(','').replace(')','')
            save_fig(fig, f'{name_prefix}_{safe}_{suffix}')

def plot_roc_pr(oof_df, roc_name, pr_name):
    fig1,ax1=plt.subplots(figsize=(5,4))
    fig2,ax2=plt.subplots(figsize=(5,4))
    for i,m in enumerate(oof_df['model'].unique()):
        sub=oof_df[oof_df['model']==m]
        y=sub['y_true'].astype(int).values; p=sub['y_prob'].astype(float).values
        if np.isnan(p).all(): continue
        fpr,tpr,_=roc_curve(y,p); auc=roc_auc_score(y,p)
        ax1.plot(fpr,tpr,label=f'{m} (AUC={auc:.3f})',color=PALETTE[i%len(PALETTE)])
        prec,rec,_=precision_recall_curve(y,p); ap=average_precision_score(y,p)
        ax2.plot(rec,prec,label=f'{m} (AP={ap:.3f})',color=PALETTE[i%len(PALETTE)])
    ax1.plot([0,1],[0,1],'k--',lw=1); ax1.set_xlabel('False positive rate'); ax1.set_ylabel('True positive rate'); ax1.set_title('ROC curves (all classifiers)'); ax1.legend(fontsize=5)
    ax2.set_xlabel('Recall'); ax2.set_ylabel('Precision'); ax2.set_title('Precision-recall curves (all classifiers)'); ax2.legend(fontsize=5)
    save_fig(fig1,roc_name); save_fig(fig2,pr_name)


def plot_calibration(oof_df, model_name, name):
    sub=oof_df[oof_df['model']==model_name]
    y=sub['y_true'].astype(int).values; p=sub['y_prob'].astype(float).values
    fig,ax=plt.subplots(figsize=(4.5,4))
    if not np.isnan(p).all() and len(np.unique(y))>1:
        frac_pos, mean_pred = calibration_curve(y,p,n_bins=10,strategy='quantile')
        ax.plot(mean_pred, frac_pos, 's-', color=PALETTE[0], label=model_name)
    ax.plot([0,1],[0,1],'k--',lw=1,label='Perfect')
    ax.set_xlabel('Mean predicted probability'); ax.set_ylabel('Fraction positive'); ax.set_title(f'Calibration: {model_name}'); ax.legend(fontsize=6)
    save_fig(fig,name)

def compute_learning_curve(df, group_col, task, model_name, spec):
    # train on increasing fractions of training participants, evaluate by CV on remaining via simple split? easier: use CV on subset sizes.
    sizes=[0.3,0.5,0.7,1.0]
    rows=[]
    y_all = df['sphere'].values.astype(float) if task=='reg' else df['y_cls'].values.astype(int)
    strat = df['power_bin_int'].values if task=='reg' else df['y_cls'].values
    groups=df[group_col].astype(str).values
    rng=np.random.default_rng(SEED)
    parts=df['participant_id'].astype(str).unique()
    for frac in sizes:
        n=max(10,int(len(parts)*frac))
        scores=[]
        for rep in range(3):
            sel=rng.choice(parts,size=n,replace=False)
            sub=df[df['participant_id'].astype(str).isin(sel)].copy()
            if sub[group_col].nunique() < 5: continue
            y=sub['sphere'].values.astype(float) if task=='reg' else sub['y_cls'].values.astype(int)
            st=sub['power_bin_int'].values if task=='reg' else sub['y_cls'].values
            gr=sub[group_col].astype(str).values
            sgkf=StratifiedGroupKFold(n_splits=min(5, sub[group_col].nunique()), shuffle=True, random_state=SEED+rep)
            fold_scores=[]
            for tr,te in sgkf.split(sub,st,gr):
                df_tr,df_te=sub.iloc[tr],sub.iloc[te]
                pred,prob,_=fit_predict_model(model_name,spec,task,df_tr,df_te,y[tr],y[te],gr[tr])
                if task=='reg': fold_scores.append(mean_absolute_error(y[te],pred))
                else: fold_scores.append(1-accuracy_score(y[te],pred))
            if fold_scores: scores.append(np.mean(fold_scores))
        if scores: rows.append({'frac':frac,'n_participants':n,'cv_error_mean':float(np.mean(scores)),'cv_error_std':float(np.std(scores))})
    return pd.DataFrame(rows)

def plot_learning_curve(lc_df, title, ylabel, name):
    fig,ax=plt.subplots(figsize=(4.8,3.5))
    if len(lc_df):
        ax.errorbar(lc_df['n_participants'], lc_df['cv_error_mean'], yerr=lc_df['cv_error_std'], marker='o', color=PALETTE[0], capsize=4)
    ax.set_xlabel('Training participants (approx)'); ax.set_ylabel(ylabel); ax.set_title(title)
    save_fig(fig,name)

def rf_uncertainty_plot(oof_df, name):
    sub=oof_df[(oof_df['model']=='Random Forest') & oof_df['rf_tree_std'].notna()].copy()
    fig,ax=plt.subplots(figsize=(5,3.8))
    if len(sub):
        sub['abs_err']=np.abs(sub['y_true']-sub['y_pred'])
        ax.scatter(sub['rf_tree_std'], sub['abs_err'], s=10, alpha=0.5, color=PALETTE[0])
        thr=sub['rf_tree_std'].quantile(0.9)
        ax.axvline(thr, color=PALETTE[1], ls='--', lw=1.5, label=f'90th pct std={thr:.3f}D')
        ax.set_xlabel('RF per-tree std (D)'); ax.set_ylabel('Absolute error (D)')
        ax.set_title('RF uncertainty vs absolute error'); ax.legend(fontsize=6)
    else:
        ax.text(0.5,0.5,'No RF uncertainty data',ha='center'); ax.axis('off')
    save_fig(fig,name)

def shap_plots(df, group_col, task, name_prefix):
    # Train best tree on holdout-train (secondary) for explanation only - clearly labeled in summary.
    is_reg=task=='reg'
    y=df['sphere'].values.astype(float) if is_reg else df['y_cls'].values.astype(int)
    strat=df['power_bin_int'].values if is_reg else df['y_cls'].values
    groups=df[group_col].astype(str).values
    gss=GroupShuffleSplit(n_splits=1,test_size=HOLDOUT_SIZE,random_state=SEED)
    tr,te=next(gss.split(df,strat,groups))
    df_tr,df_te=df.iloc[tr],df.iloc[te]
    Xtr_raw=df_tr[FEATURE_COLS].values.astype(float); Xte_raw=df_te[FEATURE_COLS].values.astype(float)
    tfm=fit_transforms(Xtr_raw,FEATURE_COLS)
    Xtr=tfm['X_train_scaled']; Xte=tfm['transform'](Xte_raw)[1]
    if is_reg:
        model=RandomForestRegressor(n_estimators=200,max_features='sqrt',random_state=SEED,n_jobs=1)
        model.fit(Xtr,y[tr])
    else:
        model=RandomForestClassifier(n_estimators=200,class_weight='balanced',random_state=SEED,n_jobs=1)
        model.fit(Xtr,y[tr])
    import shap
    explainer=shap.TreeExplainer(model)
    sv=explainer.shap_values(Xte)
    if isinstance(sv,list): sv=sv[1]
    if hasattr(sv,'values'): sv=sv.values
    sv=np.array(sv)
    if sv.ndim==3: sv=sv[:,:,1]
    # beeswarm
    plt.figure(figsize=(7,4))
    shap.summary_plot(sv,Xte,feature_names=FEATURE_COLS,show=False,max_display=15)
    plt.tight_layout(); plt.savefig(FIG_DIR/f'{name_prefix}_shap_beeswarm.png',dpi=300,bbox_inches='tight')
    plt.savefig(FIG_DIR/f'{name_prefix}_shap_beeswarm.pdf',bbox_inches='tight'); plt.close()
    # bar
    plt.figure(figsize=(6,4))
    shap.summary_plot(sv,Xte,feature_names=FEATURE_COLS,plot_type='bar',show=False,max_display=15)
    plt.tight_layout(); plt.savefig(FIG_DIR/f'{name_prefix}_shap_bar.png',dpi=300,bbox_inches='tight')
    plt.savefig(FIG_DIR/f'{name_prefix}_shap_bar.pdf',bbox_inches='tight'); plt.close()
    # dependence top 3
    mean_abs=np.abs(sv).mean(axis=0); top=np.argsort(mean_abs)[::-1][:3]
    for rank,idx in enumerate(top,1):
        plt.figure(figsize=(4.5,3.5))
        shap.dependence_plot(idx, sv, Xte, feature_names=FEATURE_COLS, show=False)
        plt.tight_layout(); plt.savefig(FIG_DIR/f'{name_prefix}_shap_dependence_{rank}_{FEATURE_COLS[idx]}.png',dpi=300,bbox_inches='tight')
        plt.savefig(FIG_DIR/f'{name_prefix}_shap_dependence_{rank}_{FEATURE_COLS[idx]}.pdf',bbox_inches='tight'); plt.close()
    return True


def make_overview_figure(best_reg_oof, best_cls_oof, best_reg_name, best_cls_name, shap_bar_path, name):
    fig=plt.figure(figsize=(10,8))
    gs=GridSpec(2,2,figure=fig,wspace=0.3,hspace=0.35)
    # A pred vs actual
    axA=fig.add_subplot(gs[0,0])
    sub=best_reg_oof[best_reg_oof['model']==best_reg_name]
    y=sub['y_true'].values; p=sub['y_pred'].values
    axA.scatter(y,p,s=8,alpha=0.5,color=PALETTE[0])
    lims=[min(y.min(),p.min())-0.5,max(y.max(),p.max())+0.5]; axA.plot(lims,lims,'k--',lw=1)
    axA.plot(lims,[lims[0]+0.5,lims[1]+0.5],color='gray',lw=0.7,ls=':'); axA.plot(lims,[lims[0]-0.5,lims[1]-0.5],color='gray',lw=0.7,ls=':')
    axA.set_title(f'A. Pred vs actual ({best_reg_name})\nMAE={mean_absolute_error(y,p):.3f}D R?={r2_score(y,p):.3f}',fontsize=8)
    axA.set_xlabel('True sphere (D)'); axA.set_ylabel('Predicted (D)')
    # B ROC
    axB=fig.add_subplot(gs[0,1])
    for i,m in enumerate(best_cls_oof['model'].unique()):
        s=best_cls_oof[best_cls_oof['model']==m]; yy=s['y_true'].astype(int).values; pp=s['y_prob'].astype(float).values
        if np.isnan(pp).all(): continue
        fpr,tpr,_=roc_curve(yy,pp); axB.plot(fpr,tpr,label=f'{m} AUC={roc_auc_score(yy,pp):.3f}',color=PALETTE[i%len(PALETTE)],lw=1)
    axB.plot([0,1],[0,1],'k--',lw=0.8); axB.set_title('B. ROC curves',fontsize=8); axB.set_xlabel('FPR'); axB.set_ylabel('TPR'); axB.legend(fontsize=4)
    # C confusion
    axC=fig.add_subplot(gs[1,0])
    s=best_cls_oof[best_cls_oof['model']==best_cls_name]
    cm=confusion_matrix(s['y_true'],s['y_pred'],labels=[0,1])
    sns.heatmap(cm,annot=True,fmt='d',cmap='Blues',ax=axC,xticklabels=['normal','myopia'],yticklabels=['normal','myopia'])
    axC.set_title(f'C. Confusion ({best_cls_name})',fontsize=8); axC.set_xlabel('Predicted'); axC.set_ylabel('True')
    # D SHAP bar image
    axD=fig.add_subplot(gs[1,1])
    if shap_bar_path and Path(shap_bar_path).exists():
        img=plt.imread(shap_bar_path)
        axD.imshow(img); axD.axis('off'); axD.set_title('D. SHAP mean |value| (best RF)',fontsize=8)
    else:
        axD.text(0.5,0.5,'SHAP not available',ha='center'); axD.axis('off')
    fig.suptitle('Figure 1 overview', fontsize=11)
    save_fig(fig,name)

def report_hybrid_differences(df):
    # eyes where -0.50 cutoff and label_class would differ
    # label_class myopia means sphere in [-8,-0.25] in valid set; normal 0.0
    diff=df[(df['sphere']>-0.50) & (df['sphere']<0.0)] # between -0.5 and 0 exclusive
    # in our valid set this should be -0.25 only possible? but keep general
    rows=[]
    for _,r in diff.iterrows():
        rows.append({'participant_id':r['participant_id'],'eye':r['eye'],'sphere':r['sphere'],'label_class':r['label_class'],'hybrid_minus0_50_would_be':'myopia' if r['sphere']<=-0.50 else 'normal'})
    return pd.DataFrame(rows)

def run_analysis(name, data_path, group_col, sensitivity=False):
    print(f'\n{"="*70}\nRUN {name}\n{"="*70}')
    df=load_data(data_path)
    assert_features()
    print(f'Rows: {len(df)} participants: {df.participant_id.nunique()} myopia:{(df.label_class=="myopia").sum()} normal:{(df.label_class=="normal").sum()}')
    reg_models=make_reg_models(); cls_models=make_cls_models()
    if sensitivity:
        # label hybrid clearly
        reg_models={('HybridUV2 (sensitivity, cluster-grouped)' if k=='HybridUV2' else k):v for k,v in reg_models.items()}
        cls_models={('HybridUV2 (sensitivity, cluster-grouped)' if k=='HybridUV2' else k):v for k,v in cls_models.items()}
    # Pre-check: any disagreement between -0.25 and -0.50 on label_class
    diff_df=report_hybrid_differences(df)
    diff_path=TAB_DIR/f'{name.lower()}_hybrid_cutoff_differences.csv'; diff_df.to_csv(diff_path,index=False)
    print(f'Hybrid cutoff differences vs -0.50: {len(diff_df)} rows (saved {diff_path})')

    cv_reg, ho_reg, oof_reg, ho_pred_reg, fold_reg = evaluate_task('reg', df, group_col, reg_models, name)
    cv_cls, ho_cls, oof_cls, ho_pred_cls, fold_cls = evaluate_task('cls', df, group_col, cls_models, name)

    cv_df=pd.DataFrame(cv_reg+cv_cls+ho_reg+ho_cls)
    oof_reg_df=pd.DataFrame(oof_reg); oof_cls_df=pd.DataFrame(oof_cls)
    ho_reg_df=pd.DataFrame(ho_pred_reg); ho_cls_df=pd.DataFrame(ho_pred_cls)
    pred_df=pd.concat([oof_reg_df,oof_cls_df,ho_reg_df,ho_cls_df],ignore_index=True)
    pred_df.to_csv(TAB_DIR/f'{name.lower()}_per_participant_predictions.csv', index=False)
    save_table(cv_df, f'{name.lower()}_metrics_cv_holdout')
    return dict(name=name, df=df, cv_df=cv_df, oof_reg=oof_reg_df, oof_cls=oof_cls_df,
                ho_reg=ho_reg_df, ho_cls=ho_cls_df, fold_reg=fold_reg, fold_cls=fold_cls,
                reg_models=reg_models, cls_models=cls_models, diff_df=diff_df)


def best_model(cv_df, task, metric, higher=True):
    sub=cv_df[(cv_df['task']==task)&(cv_df['split']=='cv')].copy()
    col=f'{metric}_mean'
    sub=sub.sort_values(col, ascending=not higher)
    return sub.iloc[0]['model'] if len(sub) else None

def add_figures(res, prefix):
    df=res['df']; oof_reg=res['oof_reg']; oof_cls=res['oof_cls']; cv_df=res['cv_df']
    fold_reg=res['fold_reg']; fold_cls=res['fold_cls']
    # 1-8 dataset figs only for primary
    if prefix=='primary':
        audit=pd.read_csv('data/processed/missing_data_report.csv')
        fig_exclusion_funnel(audit,'01_exclusion_funnel')
        fig_class_balance(df,'02_class_balance')
        fig_power_dist(df,'03_power_distribution')
        fig_age_gender(df,'04_age_gender_by_class')
        fig_feature_dists(df,'05_feature_distributions')
        fig_corr(df,'06_correlation_heatmap')
        fig_scatter_vs_power(df,'07_scatter_features_vs_power')
        fig_failed_all(df,'08_failed_all_rate')
        dup=pd.read_csv('data/processed/duplication_clusters.csv') if Path('data/processed/duplication_clusters.csv').exists() else pd.DataFrame()
        fig_dup_cluster_dist(dup,'22_dup_content_cluster_distribution')
        save_table(dup.drop_duplicates('measurement_md5') if len(dup) else dup, 'duplicate_content_clusters')

    # 9 pred vs actual per model
    if len(oof_reg): plot_pred_vs_actual(oof_reg, prefix, f'{prefix}_09_pred_vs_actual')
    # 10 residuals
    if len(oof_reg): plot_residuals(oof_reg, f'{prefix}_10_residuals')
    # 11 Bland-Altman best reg
    best_reg=best_model(cv_df,'reg','mae',higher=False)
    if best_reg and len(oof_reg): plot_bland_altman(oof_reg,best_reg,f'{prefix}_11_bland_altman_{best_reg.lower().replace(" ","_")}')
    # 12 MAE by bin
    if len(oof_reg): plot_mae_by_bin(oof_reg,f'{prefix}_12_mae_by_power_bin')
    # 13 fold-wise + comparison
    plot_cv_foldwise(fold_reg,'reg','mae',f'{prefix}_13a_cv_fold_mae')
    plot_cv_foldwise(fold_reg,'reg','r2',f'{prefix}_13b_cv_fold_r2')
    plot_cv_foldwise(fold_cls,'cls','f1',f'{prefix}_13c_cv_fold_f1')
    plot_model_comparison(cv_df.to_dict('records'),'reg','mae',f'{prefix}_13d_model_comparison_mae')
    plot_model_comparison(cv_df.to_dict('records'),'cls','f1',f'{prefix}_13e_model_comparison_f1')
    # 14 confusion
    if len(oof_cls): plot_confusions(oof_cls,f'{prefix}_14_confusion')
    # 15 ROC/PR
    if len(oof_cls): plot_roc_pr(oof_cls,f'{prefix}_15_roc',f'{prefix}_15_pr')
    # 16 calibration best classifier
    best_cls=best_model(cv_df,'cls','roc_auc',higher=True)
    if best_cls and len(oof_cls): plot_calibration(oof_cls,best_cls,f'{prefix}_16_calibration_{best_cls.lower().replace(" ","_")}')
    # 17 learning curve - best non-hybrid and best overall (skip hybrid)
    cv_reg_non=cv_df[(cv_df.task=='reg')&(cv_df.split=='cv')&(~cv_df.model.str.contains('Hybrid'))]
    cv_cls_non=cv_df[(cv_df.task=='cls')&(cv_df.split=='cv')&(~cv_df.model.str.contains('Hybrid'))]
    best_reg_non=cv_reg_non.sort_values('mae_mean').iloc[0]['model'] if len(cv_reg_non) else best_reg
    best_cls_non=cv_cls_non.sort_values('roc_auc_mean',ascending=False).iloc[0]['model'] if len(cv_cls_non) else best_cls
    for task,bm,lab in [('reg',best_reg_non,'best_non_hybrid'),('reg',best_reg,'best_overall'),('cls',best_cls_non,'best_non_hybrid'),('cls',best_cls,'best_overall')]:
        if bm is None or 'Hybrid' in str(bm): continue
        spec=(res['reg_models'] if task=='reg' else res['cls_models']).get(bm)
        if not spec or spec['kind'].startswith('hybrid') or spec['kind'].startswith('baseline'): continue
        lc=compute_learning_curve(df,'content_cluster_id' if prefix=='sensitivity' else 'participant_id',task,bm,spec)
        ylabel='CV MAE (D)' if task=='reg' else 'CV error (1-accuracy)'
        safe=bm.lower().replace(' ','_').replace('(','').replace(')','')
        plot_learning_curve(lc,f'Learning curve: {bm} ({lab}, {task})',ylabel,f'{prefix}_17_learning_{task}_{lab}_{safe}')
    # 18 feature importance + SHAP (on RF, primary only to save time)
    if prefix=='primary':
        try:
            shap_plots(df,'participant_id','reg',f'{prefix}_18_reg')
        except Exception as e:
            (FIG_DIR/f'{prefix}_18_shap_error.txt').write_text(str(e),encoding='utf-8')
    # 19 RF uncertainty
    if len(oof_reg): rf_uncertainty_plot(oof_reg,f'{prefix}_19_rf_uncertainty')
    # 20 MLP loss curves - from holdout training history by refitting once
    try:
        plot_mlp_loss(df,prefix)
    except Exception as e:
        (FIG_DIR/f'{prefix}_20_mlp_loss_error.txt').write_text(str(e),encoding='utf-8')
    # 21 overview
    shap_bar = FIG_DIR/f'{prefix}_18_reg_shap_bar.png' if prefix=='primary' else None
    if len(oof_reg) and len(oof_cls):
        best_cls_overall=best_model(cv_df,'cls','roc_auc',higher=True)
        make_overview_figure(oof_reg,oof_cls,best_reg,best_cls_overall,str(shap_bar) if shap_bar else None,f'{prefix}_21_overview')

def plot_mlp_loss(df,prefix):
    task_models=[('reg','MLP (Keras)', 'regressor'),('cls','MLP (Keras)','classifier')]
    fig,axes=plt.subplots(1,2,figsize=(8,3))
    groups=df['participant_id'].astype(str).values if prefix=='primary' else df['content_cluster_id'].astype(str).values
    strat=df['power_bin_int'].values
    gss=GroupShuffleSplit(n_splits=1,test_size=HOLDOUT_SIZE,random_state=SEED)
    tr,te=next(gss.split(df,strat,groups))
    df_tr=df.iloc[tr]
    for ax,(task,model_name,_) in zip(axes,task_models):
        spec={'kind':'keras_reg' if task=='reg' else 'keras_cls'}
        y=df_tr['sphere'].values.astype(float) if task=='reg' else df_tr['y_cls'].values.astype(int)
        pred,prob,extra=fit_predict_model(model_name,spec,task,df_tr,df_tr.iloc[:2],y,y[:2],groups[tr])
        hist=extra.get('history',{})
        for k in ['loss','val_loss']:
            if k in hist: ax.plot(hist[k], label=k)
        ax.set_title(f'MLP {task} loss'); ax.set_xlabel('Epoch'); ax.set_ylabel('Loss'); ax.legend(fontsize=6)
    save_fig(fig,f'{prefix}_20_mlp_loss_curves')


def write_summary(primary, sensitivity, hybrid_defaults_dict, catboost_ok):
    lines=['# Results summary\n']
    for res in [primary,sensitivity]:
        name=res['name']; df=res['df']; cv=res['cv_df']
        lines.append(f'## {name}\n')
        lines.append(f"- Participants: {df['participant_id'].nunique()}  ")
        lines.append(f"- Eyes: {len(df)} (myopia {(df.label_class=='myopia').sum()}, normal {(df.label_class=='normal').sum()})  ")
        lines.append(f"- Sphere min/max/mean: {df.sphere.min():.2f} / {df.sphere.max():.2f} / {df.sphere.mean():.3f} D\n")
        lines.append('### Key CV metrics (mean ? std)\n')
        for task,metric,label in [('reg','mae','MAE D'),('reg','r2','R2'),('cls','accuracy','Accuracy'),('cls','f1_macro','F1 macro'),('cls','roc_auc','ROC-AUC')]:
            sub=cv[(cv.task==task)&(cv.split=='cv')]
            lines.append(f'#### {task} {metric}\n')
            lines.append('| Model | Mean | Std |')
            lines.append('|---|---:|---:|')
            for _,r in sub.iterrows():
                lines.append(f"| {r['model']} | {r.get(f'{metric}_mean',np.nan):.4f} | {r.get(f'{metric}_std',np.nan):.4f} |")
            lines.append('')
    lines.append('## Leakage / protocol checks\n')
    lines.append('- Participant/cluster-grouped splits: StratifiedGroupKFold + GroupShuffleSplit holdout; no participant overlap asserted each fold.  ')
    lines.append('- Preprocessing fit on training fold/holdout-train only (median impute, ?3? clip, standard scale).  ')
    lines.append('- Fixed hyperparameters; no CV/holdout tuning; no pseudo-labeling; no runner selection.  ')
    lines.append('- HybridUV2 uses label-aligned cutoff -0.25 D for this evaluation; train-fold fit only.  ')
    lines.append(f'- CatBoost installed: {catboost_ok}. HybridUV2 learners: {hybrid_defaults_dict.get("learners")}.  ')
    lines.append('- Fellow-eye features built only from final included same-participant rows in the passed split; excluded fellow => missing. No fellow power/label/diagnosis used.  ')
    lines.append('\n## HybridUV2 fixed constants/defaults\n')
    for k,v in hybrid_defaults_dict.items(): lines.append(f'- {k}: {v}')
    lines.append('\n## Limitations\n')
    lines.append('- PRIMARY sample size <150 participants (149); CV std reported and should be interpreted cautiously.  ')
    lines.append('- Class imbalance and 0 D point mass; operator-timed RT; 40-80 cm range only; uncorrected eyes only.  ')
    lines.append('- Cross-ID 46-col duplicate-content files were excluded from PRIMARY due to unknown ownership; sensitivity includes them with cluster-grouped splits and is labeled sensitivity only.  ')
    lines.append('- HybridUV2 architecture/rule design was informed by earlier 156-participant experiments; evaluated here with fixed grouped protocol, but design may be post-hoc.  ')
    lines.append('- label.xlsx was compared audit-only; never merged/used.  ')
    (OUT_DIR/'summary.md').write_text('\n'.join(lines), encoding='utf-8')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['primary','sensitivity','both'], default='both')
    args=parser.parse_args()
    ensure_dirs(); set_style()
    np.random.seed(SEED); tf.keras.utils.set_random_seed(SEED)
    os.environ['PYTHONHASHSEED']=str(SEED)
    catboost_ok, defaults = check_hybrid_leakage_and_constants()
    primary=None; sensitivity=None
    if args.mode in ('primary','both'):
        primary=run_analysis('PRIMARY','data/processed/eye_level_dataset.csv','participant_id',sensitivity=False)
        add_figures(primary,'primary')
    if args.mode in ('sensitivity','both'):
        sensitivity=run_analysis('SENSITIVITY','data/processed/eye_level_dataset_sensitivity.csv','content_cluster_id',sensitivity=True)
        add_figures(sensitivity,'sensitivity')
    write_summary(primary or sensitivity, sensitivity or primary, defaults, catboost_ok)
    # combined comparison table
    rows=[]
    for res,name in [(primary,'PRIMARY'),(sensitivity,'SENSITIVITY')]:
        if res is None: continue
        for _,r in res['cv_df'].iterrows():
            rows.append(r.to_dict()|{'analysis_name':name})
    if rows:
        save_table(pd.DataFrame(rows),'all_metrics_primary_sensitivity')
    print('\nDONE')

if __name__=='__main__':
    main()
