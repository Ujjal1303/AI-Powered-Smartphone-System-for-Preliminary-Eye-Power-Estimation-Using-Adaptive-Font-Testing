import os,sys,json
from pathlib import Path
import numpy as np,pandas as pd,joblib
ROOT=Path(sys.argv[1]); V4=Path(sys.argv[2]); model=sys.argv[3]; out=sys.argv[4]
sys.path.insert(0,str(ROOT/'src')); os.chdir(ROOT)
import phase3_run1_train as p3
from config import FEATURE_COLS

def artifact_predict(artifact_path, df_te, task='reg'):
    obj=joblib.load(artifact_path)
    if isinstance(obj,dict) and obj.get('artifact_version')=='v4':
        if 'model' in obj:
            mdl=obj['model']
            if hasattr(mdl,'predict_full'):
                if obj['model_name']=='UV1':
                    X=df_te[['participant_id','eye']+FEATURE_COLS].copy()
                else:
                    extra=tuple(getattr(mdl,'extra_cols',()))
                    extra_ff=bool(getattr(mdl,'extra_ff',False))
                    X,_=p3.prepare_uv_df(df_te,extra_cols=extra,extra_ff=extra_ff)
                full=mdl.predict_full(X)
                col='sphere_pred' if 'sphere_pred' in full.columns else ('pred_sphere' if 'pred_sphere' in full.columns else full.columns[0])
                return full[col].values.astype(float)
        if 'wrapper' in obj:
            w=obj['wrapper']
            if 'keras_path' in w:
                import tensorflow as tf
                kpath=Path(w.get('keras_abs_path') or (Path(artifact_path).parent/w['keras_path']))
                if not kpath.exists(): kpath=Path(artifact_path).parent/w['keras_path']
                km=tf.keras.models.load_model(kpath)
                Xraw=df_te[FEATURE_COLS].values.astype(float)
                tfm=w.get('transform') or w.get('preprocessor')
                if hasattr(tfm,'transform_scaled'): X=tfm.transform_scaled(Xraw)
                elif isinstance(tfm,dict) and 'preprocessor' in tfm: X=tfm['preprocessor'].transform_scaled(Xraw)
                elif isinstance(tfm,dict) and 'transform' in tfm:
                    t=tfm['transform']; X=t(Xraw)[1] if callable(t) else t.transform_scaled(Xraw)
                elif callable(tfm): X=tfm(Xraw)[1]
                else: raise TypeError(str(type(tfm)))
                return km.predict(X,verbose=0).reshape(-1).astype(float)
            if 'estimator' in w:
                est=w['estimator']; tfm=w.get('transform') or w.get('preprocessor')
                Xraw=df_te[FEATURE_COLS].values.astype(float)
                if hasattr(tfm,'transform_scaled'): X=tfm.transform_scaled(Xraw)
                elif isinstance(tfm,dict) and 'preprocessor' in tfm: X=tfm['preprocessor'].transform_scaled(Xraw)
                elif isinstance(tfm,dict) and 'transform' in tfm:
                    t=tfm['transform']; X=t(Xraw)[1] if callable(t) else t.transform_scaled(Xraw)
                elif callable(tfm): X=tfm(Xraw)[1]
                else: raise TypeError(str(type(tfm)))
                return est.predict(X).astype(float)
    raise ValueError('bad artifact')

df=p3.load_eye_data(); df_te=df[df.outer_fold==1].copy().reset_index(drop=True)
pred=artifact_predict(str(V4/'models'/'fold1'/'reg'/f'{model}.joblib'), df_te, 'reg')
np.save(out, pred)
print(json.dumps({'ok':True,'n':len(pred),'head':pred[:3].tolist()}))
