"""
Preprocess the all-958 dataset for modeling.

  - Rebuilds the 958-row eye dataset (run_all958.build_dataset).
  - Participant-grouped 80/20 train/test split (StratifiedGroupKFold fold 0),
    so both eyes / cross-folder ID conflicts never straddle the split.
  - Fits TabularPreprocessor (median impute -> +/-3 sigma clip on latency
    slopes -> StandardScaler) on TRAIN ONLY.
  - Saves:
      data/all958_splits.pkl
      models/all958_preprocessor.pkl
      results/all958_preprocess_qc.csv

Usage:
  python src/preprocess_all958.py
"""

import os
import sys
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import LabelEncoder

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import FEATURE_COLS, RANDOM_STATE
from preprocess import TabularPreprocessor
from run_all958 import build_dataset, OUT_DIR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPLITS_PKL = os.path.join(ROOT, 'data', 'all958_splits.pkl')
PREP_PKL = os.path.join(ROOT, 'models', 'all958_preprocessor.pkl')
QC_CSV = os.path.join(OUT_DIR, 'all958_preprocess_qc.csv')


def preprocess_all958():
    data = build_dataset()

    # ── grouped 80/20 split (fold 0 of StratifiedGroupKFold) ────────────────
    idx = np.arange(len(data))
    y = data['y'].values
    groups = data['group'].values
    tr, te = next(StratifiedGroupKFold(
        n_splits=5, shuffle=True, random_state=RANDOM_STATE
    ).split(idx, y, groups))

    g_tr, g_te = set(groups[tr]), set(groups[te])
    overlap = g_tr & g_te
    assert not overlap, f"participant leakage across split: {overlap}"
    print(f"\nSplit: train={len(tr)} eyes / {len(g_tr)} participants | "
          f"test={len(te)} eyes / {len(g_te)} participants | "
          f"overlap={len(overlap)}")
    print(f"  train class balance: myopia={y[tr].sum()} normal={(1 - y[tr]).sum()}")
    print(f"  test  class balance: myopia={y[te].sum()} normal={(1 - y[te]).sum()}")

    X_raw = data[FEATURE_COLS].values.astype(float)

    # ── fit preprocessor on TRAIN only ───────────────────────────────────────
    pp = TabularPreprocessor(feature_cols=FEATURE_COLS)
    pp.fit(X_raw[tr])
    X_train = pp.transform_raw(X_raw[tr])
    X_train_scaled = pp.scaler.transform(X_train)
    X_test = pp.transform_raw(X_raw[te])
    X_test_scaled = pp.scaler.transform(X_test)

    splits = {
        'X_train': X_train, 'X_train_scaled': X_train_scaled,
        'X_test': X_test, 'X_test_scaled': X_test_scaled,
        'y_train': y[tr], 'y_test': y[te],
        'idx_train': tr, 'idx_test': te,
        'groups_train': groups[tr], 'groups_test': groups[te],
        'feature_cols': FEATURE_COLS,
        'label_encoder_classes': ['normal', 'myopia'],
        'mode': 'all958_grouped_holdout',
        'source_rows': len(data),
    }
    os.makedirs(os.path.dirname(SPLITS_PKL), exist_ok=True)
    joblib.dump(splits, SPLITS_PKL)
    joblib.dump(pp, PREP_PKL)
    print(f"Saved: {SPLITS_PKL}")
    print(f"Saved: {PREP_PKL}")

    # ── QC report ────────────────────────────────────────────────────────────
    qc = []
    for j, c in enumerate(FEATURE_COLS):
        col = data[c].astype(float)
        qc.append({
            'feature': c,
            'missing_n': int(col.isna().sum()),
            'missing_pct': round(100 * col.isna().mean(), 2),
            'mean': round(col.mean(), 4), 'std': round(col.std(), 4),
            'min': round(col.min(), 4), 'max': round(col.max(), 4),
            'train_imputer_median': round(float(pp.imputer.statistics_[j]), 4),
            'clip_lo': pp.clip_bounds.get(c, (np.nan, np.nan))[0],
            'clip_hi': pp.clip_bounds.get(c, (np.nan, np.nan))[1],
        })
    qc_df = pd.DataFrame(qc)
    os.makedirs(OUT_DIR, exist_ok=True)
    qc_df.to_csv(QC_CSV, index=False)
    print(f"Saved: {QC_CSV}")

    summary = pd.DataFrame([
        {'metric': 'total_eyes', 'value': len(data)},
        {'metric': 'total_participants', 'value': int(data['participant_id'].nunique())},
        {'metric': 'train_eyes', 'value': len(tr)},
        {'metric': 'test_eyes', 'value': len(te)},
        {'metric': 'train_participants', 'value': len(g_tr)},
        {'metric': 'test_participants', 'value': len(g_te)},
        {'metric': 'group_overlap', 'value': 0},
        {'metric': 'train_myopia', 'value': int(y[tr].sum())},
        {'metric': 'train_normal', 'value': int((1 - y[tr]).sum())},
        {'metric': 'test_myopia', 'value': int(y[te].sum())},
        {'metric': 'test_normal', 'value': int((1 - y[te]).sum())},
        {'metric': 'age_known_n', 'value': int(data['age'].notna().sum())},
    ])
    summary.to_csv(QC_CSV.replace('.csv', '_summary.csv'), index=False)
    print(f"Saved: {QC_CSV.replace('.csv', '_summary.csv')}")
    return splits


if __name__ == '__main__':
    preprocess_all958()
