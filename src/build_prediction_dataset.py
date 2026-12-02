"""
Build the prediction dataset from unlabeled eye rows.

Reads:
  data/raw/real_participants_unlabeled.csv   (written by build_real_dataset.py)

For every row:
  - preserves participant_id / eye / condition (metadata only)
  - renames measurement columns to the pipeline schema
  - computes near/far latency slopes (NaN when < 2 valid RT points)
  - computes age-derived features when age is known (blank otherwise)
  - applies the train-fitted transforms saved by preprocess.py
    (models/imputer.pkl, models/clip_bounds.pkl, models/scaler.pkl)

Readiness is reported in eye rows AND unique participants:
  - measurement_ready : all 8 non-age features present
  - fully_model_ready : all 11 FEATURE_COLS present (needs age)

Outputs:
  data/prediction_dataset.csv            — raw engineered features + metadata
  data/prediction_dataset_model_input.csv — transformed matrix (model-ready)
  results/prediction_readiness.csv       — readiness counts

Usage:
    python src/build_prediction_dataset.py     (run after preprocess.py)
"""

import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import FEATURE_COLS
from load_real_data import _compute_slope_from_cols, _compute_far_slope_from_cols
from feature_engineering import engineer_all_features

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNLABELED_PATH = os.path.join(ROOT, 'data', 'raw', 'real_participants_unlabeled.csv')
OUT_RAW = os.path.join(ROOT, 'data', 'prediction_dataset.csv')
OUT_MODEL = os.path.join(ROOT, 'data', 'prediction_dataset_model_input.csv')
OUT_READINESS = os.path.join(ROOT, 'results', 'prediction_readiness.csv')

MEASUREMENT_FEATURES = [
    'near_min_font', 'near_accuracy', 'near_response_time', 'latency_slope',
    'far_min_font', 'far_accuracy', 'far_response_time', 'far_latency_slope',
]
AGE_FEATURES = ['age', 'cs_factor', 'A_max']


def rename_measurement_cols(df: pd.DataFrame) -> pd.DataFrame:
    rename_map = {}
    if 'near_response_time_ms' in df.columns:
        rename_map['near_response_time_ms'] = 'near_response_time'
    if 'near_min_font_mm' in df.columns:
        rename_map['near_min_font_mm'] = 'near_min_font'
    if 'near_min_font_px' in df.columns:
        rename_map['near_min_font_px'] = 'near_min_font'
    if 'far_response_time_ms' in df.columns:
        rename_map['far_response_time_ms'] = 'far_response_time'
    if 'far_min_font_mm' in df.columns:
        rename_map['far_min_font_mm'] = 'far_min_font'
    if 'far_min_font_px' in df.columns:
        rename_map['far_min_font_px'] = 'far_min_font'
    return df.rename(columns=rename_map)


def build():
    if not os.path.exists(UNLABELED_PATH):
        raise FileNotFoundError(
            f"{UNLABELED_PATH} not found. Run build_real_dataset.py first."
        )

    df = pd.read_csv(UNLABELED_PATH)
    print(f"Loaded {len(df)} unlabeled eye rows "
          f"({df['participant_id'].nunique()} unique participants) "
          f"from {UNLABELED_PATH}")
    if len(df) == 0:
        print("Nothing to do.")
        return

    df = rename_measurement_cols(df)

    # ── Latency slopes (NaN when < 2 valid RT points) ────────────────────────
    near_rt_cols = sorted(
        [c for c in df.columns if c.startswith('near_rt_')],
        key=lambda c: float(c.replace('near_rt_', '').replace('mm', '').replace('pt', '.')),
    )
    far_rt_cols = sorted(
        [c for c in df.columns if c.startswith('far_rt_')],
        key=lambda c: float(c.replace('far_rt_', '').replace('mm', '').replace('pt', '.')),
    )
    if len(near_rt_cols) >= 2:
        df['latency_slope'] = _compute_slope_from_cols(df, near_rt_cols, 'near_rt_')
    else:
        df['latency_slope'] = np.nan
    if len(far_rt_cols) >= 2:
        df['far_latency_slope'] = _compute_far_slope_from_cols(df, far_rt_cols, 'far_rt_')
    else:
        df['far_latency_slope'] = np.nan

    # ── Age-derived features (blank age → NaN) ───────────────────────────────
    age = pd.to_numeric(df.get('age'), errors='coerce')
    df['age'] = age
    df['A_max'] = np.maximum(0, 25 - 0.4 * age)
    df['cs_factor'] = np.maximum(0.60, 1.0 - 0.006 * np.maximum(0, age - 20))

    # ── Shared feature engineering (acc_reserve_ratio etc.) ──────────────────
    df = engineer_all_features(df, synthetic_mode=False)

    # ── Readiness (raw, before imputation) ───────────────────────────────────
    meas_ok = df[MEASUREMENT_FEATURES].notna().all(axis=1)
    full_ok = df[FEATURE_COLS].notna().all(axis=1)
    df['measurement_ready'] = meas_ok
    df['fully_model_ready'] = full_ok

    n_rows = len(df)
    n_part = df['participant_id'].nunique()
    part_meas = df.loc[meas_ok, 'participant_id'].nunique()
    part_full = df.loc[full_ok, 'participant_id'].nunique()

    print(f"\n── Prediction readiness " + "─" * 37)
    print(f"  Total eye rows / participants:        {n_rows} / {n_part}")
    print(f"  Measurement-ready (8 features):       {meas_ok.sum()} rows / "
          f"{part_meas} participants")
    print(f"  Fully model-ready (all 11 features):  {full_ok.sum()} rows / "
          f"{part_full} participants")
    missing_age = int(df['age'].isna().sum())
    print(f"  Rows missing age (imputed at predict): {missing_age}")
    missing_meas = int((~meas_ok).sum())
    print(f"  Rows missing measurement features:     {missing_meas}")
    print("─" * 60)

    readiness = pd.DataFrame([
        {'scope': 'total', 'eye_rows': n_rows, 'unique_participants': n_part},
        {'scope': 'measurement_ready',
         'eye_rows': int(meas_ok.sum()), 'unique_participants': part_meas},
        {'scope': 'fully_model_ready',
         'eye_rows': int(full_ok.sum()), 'unique_participants': part_full},
        {'scope': 'missing_age',
         'eye_rows': missing_age,
         'unique_participants': int(df.loc[df['age'].isna(), 'participant_id'].nunique())},
        {'scope': 'missing_measurements',
         'eye_rows': missing_meas,
         'unique_participants': int(df.loc[~meas_ok, 'participant_id'].nunique())},
    ])
    os.makedirs(os.path.dirname(OUT_READINESS), exist_ok=True)
    readiness.to_csv(OUT_READINESS, index=False)

    # ── Raw prediction dataset (condition kept as metadata only) ─────────────
    meta_cols = ['participant_id', 'eye', 'source_file', 'condition',
                 'gender', 'sphere_od', 'sphere_os', 'sphere',
                 'measurement_ready', 'fully_model_ready']
    meta_cols = [c for c in meta_cols if c in df.columns]
    feature_cols = [c for c in FEATURE_COLS if c in df.columns]
    raw_out = df[meta_cols + [c for c in feature_cols if c not in meta_cols]]
    # keep any remaining engineered metadata (disambiguation etc.) out — features only
    df.to_csv(OUT_RAW, index=False)
    print(f"\nSaved: {OUT_RAW} ({len(df)} rows)")

    # ── Model input: apply train-fitted transforms ───────────────────────────
    try:
        from preprocess import apply_transforms, load_transforms
        tf = load_transforms()
        X_raw = df[FEATURE_COLS].values.astype(float)
        X_scaled = apply_transforms(X_raw, tf=tf, scale=True)
        model_df = pd.DataFrame(X_scaled,
                                columns=[f'{c}__scaled' for c in FEATURE_COLS])
        model_df.insert(0, 'participant_id', df['participant_id'].values)
        model_df.insert(1, 'eye', df['eye'].values)
        if 'condition' in df.columns:
            model_df.insert(2, 'condition', df['condition'].values)
        model_df['measurement_ready'] = meas_ok.values
        model_df['fully_model_ready'] = full_ok.values
        model_df.to_csv(OUT_MODEL, index=False)
        print(f"Saved: {OUT_MODEL} "
              f"(train-fitted imputer → clip → scaler applied to all {len(df)} rows)")
    except FileNotFoundError as exc:
        print(f"WARNING: transforms not available ({exc}). "
              f"Run preprocess.py first; skipped {OUT_MODEL}.")

    print(f"Saved: {OUT_READINESS}")


if __name__ == '__main__':
    build()
