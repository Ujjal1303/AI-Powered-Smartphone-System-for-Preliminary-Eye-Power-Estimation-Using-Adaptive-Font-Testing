import json
from pathlib import Path
import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / 'models' / 'artifacts'

MODEL_SPECS = {
    'reg_uv2': {'task':'reg','model':'UV2','label':'UV2 regression ensemble'},
    'cls_rf':  {'task':'cls','model':'Random_Forest','label':'Random Forest classification ensemble'},
    'cls_uv2': {'task':'cls','model':'UV2','label':'UV2 classification ensemble (secondary)'},
}

class LoadedModel:
    def __init__(self, task, model, fold, obj, path):
        self.task=task; self.model=model; self.fold=fold; self.obj=obj; self.path=str(path)
        self.meta = obj if isinstance(obj, dict) else {}
        self.model_obj = obj.get('model') if isinstance(obj, dict) else obj
        self.wrapper = obj.get('wrapper') if isinstance(obj, dict) else None

    @property
    def config_meta(self):
        m = self.model_obj
        return {
            'task': self.task, 'model': self.model, 'fold': self.fold,
            'artifact_version': self.meta.get('artifact_version'),
            'cutoff': self.meta.get('cutoff'),
            'feature_cols': self.meta.get('feature_cols'),
            'model_class': type(m).__name__ if m is not None else None,
            'use_fellow': getattr(m,'use_fellow',None),
            'use_deltas': getattr(m,'use_deltas',None),
            'meta_alpha': getattr(m,'meta_alpha',None),
            'meta_kind': getattr(m,'meta_kind',None),
            'learners': list(getattr(m,'learners',())) if getattr(m,'learners',None) is not None else None,
            'extra_cols': list(getattr(m,'extra_cols',())) if getattr(m,'extra_cols',None) is not None else None,
            'extra_ff': getattr(m,'extra_ff',None),
            'threshold_': getattr(m,'threshold_',0.5 if self.task=='cls' else None),
        }


def load_ensembles():
    ensembles={}
    for key, spec in MODEL_SPECS.items():
        folds=[]
        for fold in range(1,6):
            path = ARTIFACTS / f'fold{fold}' / spec['task'] / f"{spec['model']}.joblib"
            if not path.exists():
                raise FileNotFoundError(f'Missing artifact: {path}')
            obj = joblib.load(path)
            folds.append(LoadedModel(spec['task'], spec['model'], fold, obj, path))
        ensembles[key]=folds
    return ensembles


def ensemble_config_summary(ensembles):
    out={}
    for k, folds in ensembles.items():
        metas=[f.config_meta for f in folds]
        keys=sorted({kk for m in metas for kk in m.keys()})
        uniform={}
        for kk in keys:
            vals=[json.dumps(m.get(kk), sort_keys=True, default=str) for m in metas]
            uniform[kk]=len(set(vals))==1
        out[k]={'n_folds':len(folds),'uniform':uniform,'folds':metas}
    return out
