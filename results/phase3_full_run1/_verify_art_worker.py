import os,sys,json
from pathlib import Path
import numpy as np,pandas as pd,joblib
ROOT=Path(sys.argv[1]); outdir=Path(sys.argv[2]); task=sys.argv[3]; fold=int(sys.argv[4]); model=sys.argv[5]
sys.path.insert(0,str(ROOT/'src')); os.chdir(ROOT)
import phase3_full_run1 as p3
from config import FEATURE_COLS
df=p3.load_eye_data(); df_te=df[df.outer_fold==fold].copy().reset_index(drop=True)
art=outdir/'models'/f'fold{fold}'/task/f'{model}.joblib'
obj=joblib.load(art)
if isinstance(obj,dict) and obj.get('artifact_version')=='v4':
    if 'model' in obj:
        mdl=obj['model']
        if model=='UV1': X=df_te[['participant_id','eye']+FEATURE_COLS].copy()
        else:
            extra=tuple(getattr(mdl,'extra_cols',()))
            extra_ff=bool(getattr(mdl,'extra_ff',False))
            X,_=p3.prepare_uv_df(df_te,extra_cols=extra,extra_ff=extra_ff)
        full=mdl.predict_full(X)
        col='sphere_pred' if 'sphere_pred' in full.columns else ('pred_sphere' if 'pred_sphere' in full.columns else [c for c in full.columns if 'pred' in c.lower()][0])
        pred=full[col].values.astype(float)
    elif 'wrapper' in obj:
        w=obj['wrapper']
        Xraw=df_te[FEATURE_COLS].values.astype(float)
        tfm=w.get('transform') or w.get('preprocessor')
        if hasattr(tfm,'transform_scaled'): X=tfm.transform_scaled(Xraw)
        elif isinstance(tfm,dict) and 'preprocessor' in tfm: X=tfm['preprocessor'].transform_scaled(Xraw)
        elif isinstance(tfm,dict) and 'transform' in tfm:
            t=tfm['transform']; X=t(Xraw)[1] if callable(t) else t.transform_scaled(Xraw)
        elif callable(tfm): X=tfm(Xraw)[1]
        else: raise TypeError(str(type(tfm)))
        if 'keras_path' in w:
            import tensorflow as tf
            kpath=Path(w.get('keras_abs_path') or (art.parent/w['keras_path']))
            if not kpath.exists(): kpath=art.parent/w['keras_path']
            km=tf.keras.models.load_model(kpath)
            pred=km.predict(X,verbose=0).reshape(-1).astype(float)
        else:
            est=w['estimator']; pred=est.predict(X)
            if task=='cls' and hasattr(est,'predict_proba'): pred=est.predict_proba(X)[:,1]
            pred=np.asarray(pred).reshape(-1).astype(float)
    else: raise ValueError('bad')
else: raise ValueError('not v4')
np.save(sys.argv[6], pred)
print(len(pred))
