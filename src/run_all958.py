"""
Use ALL 958 raw per-eye CSVs (myopia + Normal folders) for binary
classification: myopia vs normal.

Design:
  - Every file under data/raw/real_participant/{myopia,Normal} is used.
  - Target = source folder label (myopia / normal), regardless of Excel sphere.
  - Age/gender joined from label.xlsx when the participant ID is known;
    age is median-imputed from the training fold otherwise.
  - Features: the standard FEATURE_COLS (near/far accuracy, response time,
    min font, latency slopes, age-derived A_max / cs_factor).
  - Both eyes (and any duplicate IDs across folders) stay in the same fold
    via participant-grouped StratifiedGroupKFold.
  - Models: Logistic Regression, Random Forest, XGBoost.

Outputs:
  results/all958_metrics.csv
  results/all958_predictions.csv
  results/all958_confusion_matrix_<model>.csv
  results/all958_dataset.csv   (the assembled 958-row dataset)

Usage:
  python src/run_all958.py
"""

import os
import re
import sys
import time
import numpy as np
import pandas as pd
import joblib

from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, f1_score, precision_score,
    recall_score, roc_auc_score, classification_report, confusion_matrix,
)
import xgboost as xgb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import FEATURE_COLS, RANDOM_STATE
from feature_engineering import compute_latency_slope, compute_far_latency_slope

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(ROOT, 'data', 'raw')
PARTICIPANT_DIR = os.path.join(RAW_DIR, 'real_participant')
LABEL_XLSX = os.path.join(RAW_DIR, 'label.xlsx')
OUT_DIR = os.path.join(ROOT, 'results')

N_SPLITS = 5


# ── Data assembly ────────────────────────────────────────────────────────────

def parse_filename(filename):
    name = os.path.splitext(filename)[0]
    m_pid = re.search(r'p\((\d+)\)', name)
    m_eye = re.search(r'(left|right)', name, re.IGNORECASE)
    pid = int(m_pid.group(1)) if m_pid else None
    eye = m_eye.group(1).lower() if m_eye else None
    return pid, eye


def slope_from(row, cols, prefix, slope_fn):
    rt = {}
    for c in cols:
        size = c.replace(prefix, '').replace('mm', '').replace('pt', '.')
        try:
            size_f = float(size)
        except ValueError:
            continue
        v = row.get(c)
        if pd.notna(v) and v > 0:
            rt[size_f] = float(v)
    if len(rt) < 2:
        return np.nan
    return slope_fn(rt)


def load_age_lookup():
    if not os.path.exists(LABEL_XLSX):
        return {}
    xl = pd.read_excel(LABEL_XLSX).dropna(subset=['Participant ID'])
    lookup = {}
    for _, r in xl.iterrows():
        pid = int(r['Participant ID'])
        age = r.get('Age')
        try:
            age = float(age) if pd.notna(age) else np.nan
        except (TypeError, ValueError):
            age = np.nan
        lookup[pid] = age
    return lookup


def build_dataset():
    age_lookup = load_age_lookup()
    rows = []
    skipped = []

    for folder, label in (('myopia', 'myopia'), ('Normal', 'normal')):
        dir_path = os.path.join(PARTICIPANT_DIR, folder)
        if not os.path.isdir(dir_path):
            continue
        for fname in sorted(os.listdir(dir_path)):
            if not fname.endswith('.csv'):
                continue
            path = os.path.join(dir_path, fname)
            try:
                df = pd.read_csv(path)
            except Exception as e:
                skipped.append((fname, f'read_error: {e}'))
                continue
            if len(df) == 0:
                skipped.append((fname, 'empty'))
                continue
            r = df.iloc[0].to_dict()
            pid, eye = parse_filename(fname)

            row = {
                'participant_id': pid,
                'eye': eye,
                'source_file': f'{folder}/{fname}',
                'label': label,
                'y': 1 if label == 'myopia' else 0,
                'age': age_lookup.get(pid, np.nan),
            }

            # core measurements (raw column names use _ms / _mm suffixes)
            row['near_accuracy'] = r.get('near_accuracy')
            row['near_response_time'] = r.get('near_response_time_ms')
            row['near_min_font'] = r.get('near_min_font_mm')
            row['far_accuracy'] = r.get('far_accuracy')
            row['far_response_time'] = r.get('far_response_time_ms')
            row['far_min_font'] = r.get('far_min_font_mm')

            near_rt_cols = sorted(
                [c for c in df.columns if c.startswith('near_rt_')],
                key=lambda c: float(c.replace('near_rt_', '').replace('mm', '')
                                    .replace('pt', '.')),
            )
            far_rt_cols = sorted(
                [c for c in df.columns if c.startswith('far_rt_')],
                key=lambda c: float(c.replace('far_rt_', '').replace('mm', '')
                                    .replace('pt', '.')),
            )
            row['latency_slope'] = slope_from(r, near_rt_cols, 'near_rt_',
                                              compute_latency_slope)
            row['far_latency_slope'] = slope_from(r, far_rt_cols, 'far_rt_',
                                                  compute_far_latency_slope)

            age = row['age']
            row['A_max'] = (np.maximum(0, 25 - 0.4 * age)
                            if pd.notna(age) else np.nan)
            row['cs_factor'] = (np.maximum(0.60, 1.0 - 0.006 * np.maximum(0, age - 20))
                                if pd.notna(age) else np.nan)
            rows.append(row)

    data = pd.DataFrame(rows)

    # group id: same participant number (incl. cross-folder conflicts) -> one group
    fallback = pd.Series(-np.arange(len(data)) - 1, index=data.index)
    data['group'] = data['participant_id'].fillna(fallback).astype(int)

    print(f"Assembled {len(data)} eye rows from {PARTICIPANT_DIR}")
    print(f"  myopia: {(data['y'] == 1).sum()}   normal: {(data['y'] == 0).sum()}")
    print(f"  unique participants: {data['participant_id'].nunique()} "
          f"(grouped folds: {data['group'].nunique()})")
    print(f"  age known: {data['age'].notna().sum()} / {len(data)}")
    if skipped:
        print(f"  skipped files: {len(skipped)}")
        for s in skipped[:10]:
            print(f"    {s}")
    missing_feats = [f for f in FEATURE_COLS if f not in data.columns]
    if missing_feats:
        raise ValueError(f"Missing features: {missing_feats}")
    return data


# ── Training / evaluation ────────────────────────────────────────────────────

def make_pipelines():
    return {
        'Logistic Regression': Pipeline([
            ('imputer', SimpleImputer(strategy='median')),
            ('scaler', StandardScaler()),
            ('clf', LogisticRegression(max_iter=2000, class_weight='balanced',
                                       random_state=RANDOM_STATE)),
        ]),
        'Random Forest': Pipeline([
            ('imputer', SimpleImputer(strategy='median')),
            ('clf', RandomForestClassifier(
                n_estimators=300, class_weight='balanced_subsample',
                random_state=RANDOM_STATE, n_jobs=-1)),
        ]),
        'XGBoost': Pipeline([
            ('imputer', SimpleImputer(strategy='median')),
            ('clf', xgb.XGBClassifier(
                n_estimators=300, max_depth=5, learning_rate=0.05,
                subsample=0.9, colsample_bytree=0.9,
                scale_pos_weight=1.0, random_state=RANDOM_STATE, n_jobs=-1,
                eval_metric='logloss')),
        ]),
    }


def holdout_evaluate(data, splits):
    """Fit on the preprocessed 80/20 grouped split, evaluate on held-out test."""
    tr, te = splits['idx_train'], splits['idx_test']
    X = data[FEATURE_COLS].values
    y = data['y'].values

    metric_rows, pred_rows = [], []
    for name, pipe in make_pipelines().items():
        pipe.fit(X[tr], y[tr])
        pred = pipe.predict(X[te])
        proba = (pipe.predict_proba(X[te])[:, 1]
                 if hasattr(pipe.named_steps['clf'], 'predict_proba')
                 else np.full(len(te), np.nan))
        row = {
            'protocol': 'holdout', 'model': name, 'n': int(len(te)),
            'accuracy': accuracy_score(y[te], pred),
            'balanced_accuracy': balanced_accuracy_score(y[te], pred),
            'precision_myopia': precision_score(y[te], pred),
            'recall_myopia': recall_score(y[te], pred),
            'f1_myopia': f1_score(y[te], pred),
            'f1_weighted': f1_score(y[te], pred, average='weighted'),
        }
        if np.isfinite(proba).all():
            row['roc_auc'] = roc_auc_score(y[te], proba)
        else:
            row['roc_auc'] = np.nan
        metric_rows.append(row)
        print(f"HOLDOUT {name}: acc={row['accuracy']:.4f} "
              f"AUC={row['roc_auc']:.4f} F1={row['f1_myopia']:.4f}")
        cm = pd.DataFrame(confusion_matrix(y[te], pred),
                          index=['normal', 'myopia'],
                          columns=['normal', 'myopia'])
        cm.to_csv(os.path.join(OUT_DIR,
                               f'all958_holdout_cm_'
                               f'{name.lower().replace(" ", "_")}.csv'))
        for i, idx in enumerate(te):
            pred_rows.append({
                'split': 'holdout', 'fold': 0, 'row': int(idx),
                'source_file': data.iloc[idx]['source_file'],
                'participant_id': data.iloc[idx]['participant_id'],
                'model': name, 'y_true': int(y[idx]),
                'y_pred': int(pred[i]), 'y_proba': float(proba[i]),
            })
    return pd.DataFrame(metric_rows), pd.DataFrame(pred_rows)


def evaluate(data):
    X = data[FEATURE_COLS].values
    y = data['y'].values
    groups = data['group'].values

    cv = StratifiedGroupKFold(n_splits=N_SPLITS, shuffle=True,
                              random_state=RANDOM_STATE)

    metrics_rows = []
    pred_rows = []
    oof = {name: np.full(len(y), -1) for name in make_pipelines()}
    oof_proba = {name: np.full(len(y), np.nan) for name in make_pipelines()}
    feature_importance = {}

    for fold, (tr, te) in enumerate(cv.split(X, y, groups), start=1):
        print(f"\n── Fold {fold}/{N_SPLITS}: train={len(tr)} test={len(te)} "
              f"(test myopia={y[te].sum()}, normal={(1 - y[te]).sum()})")
        for name, pipe in make_pipelines().items():
            pipe.fit(X[tr], y[tr])
            pred = pipe.predict(X[te])
            oof[name][te] = pred
            if hasattr(pipe.named_steps['clf'], 'predict_proba'):
                oof_proba[name][te] = pipe.predict_proba(X[te])[:, 1]
            for i, idx in enumerate(te):
                pred_rows.append({
                    'split': 'cv', 'fold': fold, 'row': int(idx),
                    'source_file': data.iloc[idx]['source_file'],
                    'participant_id': data.iloc[idx]['participant_id'],
                    'model': name, 'y_true': int(y[idx]),
                    'y_pred': int(pred[i]),
                    'y_proba': (float(oof_proba[name][idx])
                                if np.isfinite(oof_proba[name][idx]) else np.nan),
                })

    # aggregate OOF metrics
    for name in make_pipelines():
        pred = oof[name]
        valid = pred >= 0
        yt, yp = y[valid], pred[valid]
        row = {
            'protocol': 'cv', 'model': name,
            'n': int(valid.sum()),
            'accuracy': accuracy_score(yt, yp),
            'balanced_accuracy': balanced_accuracy_score(yt, yp),
            'precision_myopia': precision_score(yt, yp),
            'recall_myopia': recall_score(yt, yp),
            'f1_myopia': f1_score(yt, yp),
            'f1_weighted': f1_score(yt, yp, average='weighted'),
        }
        proba = oof_proba[name][valid]
        if np.isfinite(proba).all():
            row['roc_auc'] = roc_auc_score(yt, proba)
        else:
            row['roc_auc'] = np.nan
        metrics_rows.append(row)

        print(f"\n{name} — out-of-fold ({row['n']} eyes):")
        print(f"  accuracy={row['accuracy']:.4f}  "
              f"balanced_acc={row['balanced_accuracy']:.4f}  "
              f"F1(myo)={row['f1_myopia']:.4f}  "
              f"AUC={row['roc_auc']:.4f}")
        print(classification_report(yt, yp, target_names=['normal', 'myopia'],
                                    digits=4))
        cm = pd.DataFrame(confusion_matrix(yt, yp),
                          index=['normal', 'myopia'],
                          columns=['normal', 'myopia'])
        cm.to_csv(os.path.join(OUT_DIR,
                               f'all958_confusion_matrix_'
                               f'{name.lower().replace(" ", "_")}.csv'))

    # feature importance from a final full-data Random Forest
    final_rf = make_pipelines()['Random Forest']
    final_rf.fit(X, y)
    imp = final_rf.named_steps['clf'].feature_importances_
    feature_importance = (pd.DataFrame({'feature': FEATURE_COLS,
                                        'importance': imp})
                          .sort_values('importance', ascending=False))
    joblib.dump(final_rf, os.path.join(ROOT, 'models', 'all958_rf.pkl'))

    metrics_df = pd.DataFrame(metrics_rows)
    preds_df = pd.DataFrame(pred_rows)
    return metrics_df, preds_df, feature_importance


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'models'), exist_ok=True)
    t0 = time.time()

    data = build_dataset()
    data.to_csv(os.path.join(OUT_DIR, 'all958_dataset.csv'), index=False)
    print(f"Saved: results/all958_dataset.csv")

    metrics_df, preds_df, imp_df = evaluate(data)

    # ── held-out 80/20 grouped split (from preprocess_all958.py) ─────────────
    splits_pkl = os.path.join(ROOT, 'data', 'all958_splits.pkl')
    if os.path.exists(splits_pkl):
        splits = joblib.load(splits_pkl)
        ho_metrics, ho_preds = holdout_evaluate(data, splits)
        metrics_df = pd.concat([metrics_df, ho_metrics], ignore_index=True)
        preds_df = pd.concat([preds_df, ho_preds], ignore_index=True)
        ho_metrics.to_csv(os.path.join(OUT_DIR, 'all958_holdout_metrics.csv'),
                          index=False)
        ho_preds.to_csv(os.path.join(OUT_DIR, 'all958_holdout_predictions.csv'),
                        index=False)
        print("Saved: results/all958_holdout_metrics.csv")
        print("Saved: results/all958_holdout_predictions.csv")
    else:
        print(f"NOTE: {splits_pkl} missing — run src/preprocess_all958.py "
              "for holdout metrics")

    metrics_df.to_csv(os.path.join(OUT_DIR, 'all958_metrics.csv'), index=False)
    preds_df.to_csv(os.path.join(OUT_DIR, 'all958_predictions.csv'), index=False)
    imp_df.to_csv(os.path.join(OUT_DIR, 'all958_feature_importance.csv'),
                  index=False)

    print("\n" + "=" * 64)
    print("ALL-958 RESULTS (5-fold participant-grouped CV, out-of-fold)")
    print("=" * 64)
    print(metrics_df.to_string(index=False,
                               float_format=lambda v: f'{v:.4f}'))
    print(f"\nSaved: results/all958_metrics.csv")
    print(f"Saved: results/all958_predictions.csv")
    print(f"Saved: results/all958_feature_importance.csv")
    print(f"Saved: models/all958_rf.pkl")
    print(f"Elapsed: {time.time() - t0:.1f}s")


if __name__ == '__main__':
    main()
