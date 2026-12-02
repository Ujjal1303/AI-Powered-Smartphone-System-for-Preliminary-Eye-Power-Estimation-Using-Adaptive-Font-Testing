"""
VisionScreen Pro — Preprocessing Pipeline

Behaviour controlled by src/config.py:

  TRAIN_ON_REAL = True  (recommended when sufficient real data exists)
    → loads real processed data only
    → participant-grouped 80/20 split (both eyes / repeat measurements of a
      participant never straddle train and test)
    → median imputation, ±3σ clipping, and StandardScaler all FIT ON TRAIN
      ONLY and saved (models/imputer.pkl, models/clip_bounds.pkl,
      models/scaler.pkl) for reuse on evaluation and prediction data
    → mode='real_only' for downstream scripts

  COMBINE_REAL_AND_SYNTHETIC = True  (fallback when TRAIN_ON_REAL=False)
    → real participants → TEST SET ONLY
    → synthetic         → TRAIN SET ONLY
    → transforms fit on synthetic train only

  COMBINE_REAL_AND_SYNTHETIC = False  (default fallback)
    → loads synthetic dataset only; stratified row split

No imputation ever uses the true target class (no group-wise fill by label).

3-class labels: myopia (0), normal (1), hyperopia (2)
LabelEncoder is fit on the training labels and saved for inference.
"""

import sys
import os
import argparse
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split, StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.impute import SimpleImputer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import (
    FEATURE_COLS, RANDOM_STATE,
    REAL_DATA_PROCESSED_PATH, SYNTHETIC_DATA_PATH, PHYSICS_DATA_PATH,
    COMBINE_REAL_AND_SYNTHETIC, MIN_REAL_FOR_COMBINE, TRAIN_ON_REAL,
)


def load_synthetic() -> pd.DataFrame:
    for path in [SYNTHETIC_DATA_PATH, PHYSICS_DATA_PATH]:
        if os.path.exists(path):
            print(f"Loading synthetic: {path}")
            df = pd.read_csv(path)
            df['source'] = df.get('source', 'synthetic')
            return df
    raise FileNotFoundError(
        "No synthetic dataset found. Run data_generator.py or ctgan_generator.py first."
    )


def load_real():
    if not os.path.exists(REAL_DATA_PROCESSED_PATH):
        return None
    df = pd.read_csv(REAL_DATA_PROCESSED_PATH)
    if len(df) < MIN_REAL_FOR_COMBINE:
        print(f"WARNING: Only {len(df)} real rows found (minimum {MIN_REAL_FOR_COMBINE}). "
              f"Falling back to synthetic-only mode.")
        return None
    df['source'] = 'real'
    return df


class TabularPreprocessor:
    """Stable, picklable train-fitted tabular preprocessor.

    Preserves exact behavior: median impute -> +/-3 sigma clip on configured
    latency slope columns only -> StandardScaler. All state is plain attributes.
    """

    def __init__(self, feature_cols=None, clip_cols=None):
        self.feature_cols = list(feature_cols or FEATURE_COLS)
        self.clip_cols = list(clip_cols if clip_cols is not None else ['latency_slope', 'far_latency_slope'])
        self.imputer = None
        self.scaler = None
        self.clip_bounds = {}
        self.fitted = False

    def fit(self, X_train_raw: np.ndarray):
        X = np.asarray(X_train_raw, dtype=float)
        self.imputer = SimpleImputer(strategy='median', keep_empty_features=True)
        X_tr = self.imputer.fit_transform(X)
        self.clip_bounds = {}
        clip_set = set(self.clip_cols) & set(self.feature_cols)
        for j, col in enumerate(self.feature_cols):
            if col not in clip_set:
                continue
            med = float(np.median(X_tr[:, j]))
            std = float(np.std(X_tr[:, j]))
            lo, hi = med - 3 * std, med + 3 * std
            self.clip_bounds[col] = (lo, hi)
            X_tr[:, j] = np.clip(X_tr[:, j], lo, hi)
        self.scaler = StandardScaler()
        self.scaler.fit(X_tr)
        self.fitted = True
        return self

    def transform_raw(self, X_raw: np.ndarray):
        if not self.fitted:
            raise RuntimeError('TabularPreprocessor not fitted')
        X = self.imputer.transform(np.asarray(X_raw, dtype=float))
        for j, col in enumerate(self.feature_cols):
            if col in self.clip_bounds:
                lo, hi = self.clip_bounds[col]
                X[:, j] = np.clip(X[:, j], lo, hi)
        return X

    def transform(self, X_raw: np.ndarray):
        X = self.transform_raw(X_raw)
        return X, self.scaler.transform(X)

    def transform_scaled(self, X_raw: np.ndarray):
        return self.transform(X_raw)[1]

    def get_state(self):
        return {
            'class': self.__class__.__name__,
            'module': self.__class__.__module__,
            'feature_cols': list(self.feature_cols),
            'clip_cols': list(self.clip_cols),
            'clip_bounds': {k: [float(v[0]), float(v[1])] for k, v in self.clip_bounds.items()},
            'fitted': bool(self.fitted),
            'imputer_statistics_': self.imputer.statistics_.tolist() if self.imputer is not None else None,
            'scaler_mean_': self.scaler.mean_.tolist() if self.scaler is not None else None,
            'scaler_scale_': self.scaler.scale_.tolist() if self.scaler is not None else None,
        }


def fit_transforms(X_train_raw: np.ndarray, feature_cols=None):
    """Fit imputer -> clip bounds -> scaler on TRAIN data only.

    Returns dict with fitted objects and a stable transform callable.
    Backward compatible with existing callers.
    """
    pp = TabularPreprocessor(feature_cols=feature_cols or FEATURE_COLS)
    pp.fit(X_train_raw)
    X_tr = pp.transform_raw(X_train_raw)
    X_tr_scaled = pp.scaler.transform(X_tr)
    return {
        'imputer': pp.imputer,
        'clip_bounds': pp.clip_bounds,
        'scaler': pp.scaler,
        'transform': pp.transform,  # bound method on module-level class - picklable
        'preprocessor': pp,
        'X_train': X_tr,
        'X_train_scaled': X_tr_scaled,
    }


def save_transforms(tf):
    os.makedirs('models', exist_ok=True)
    joblib.dump(tf['imputer'], 'models/imputer.pkl')
    joblib.dump(tf['clip_bounds'], 'models/clip_bounds.pkl')
    joblib.dump(tf['scaler'], 'models/scaler.pkl')


def load_transforms():
    """Load the train-fitted imputer/clip/scaler saved by preprocess()."""
    return {
        'imputer': joblib.load('models/imputer.pkl'),
        'clip_bounds': joblib.load('models/clip_bounds.pkl'),
        'scaler': joblib.load('models/scaler.pkl'),
        'feature_cols': FEATURE_COLS,
    }


def apply_transforms(X_raw: np.ndarray, tf=None, scale: bool = True):
    """Apply saved train-fitted transforms to raw feature rows."""
    tf = tf or load_transforms()
    X = tf['imputer'].transform(np.asarray(X_raw, dtype=float))
    for j, col in enumerate(tf['feature_cols']):
        if col in tf['clip_bounds']:
            lo, hi = tf['clip_bounds'][col]
            X[:, j] = np.clip(X[:, j], lo, hi)
    if scale:
        return tf['scaler'].transform(X)
    return X


def _split_indices(df, y_cls, groups=None, test_size=0.20):
    """Return (train_idx, test_idx).

    With groups (participant_id): StratifiedGroupKFold — one fold held out as
    test so all rows of a participant stay on one side. Without groups:
    stratified row-level split.
    """
    idx = np.arange(len(df))
    if groups is not None and len(np.unique(groups)) >= 5:
        sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True,
                                    random_state=RANDOM_STATE)
        train_idx, test_idx = next(sgkf.split(idx, y_cls, groups))
        return train_idx, test_idx
    train_idx, test_idx = train_test_split(
        idx, test_size=test_size, random_state=RANDOM_STATE, stratify=y_cls
    )
    return train_idx, test_idx


def preprocess(data_path: str = None):
    required_cols = ['sphere', 'label']   # features may contain NaN

    if data_path:
        # Explicit path override (useful for one-off runs)
        if not os.path.exists(data_path):
            raise FileNotFoundError(f"Specified data path not found: {data_path}")
        print(f"Loading specified dataset: {data_path}")
        df = pd.read_csv(data_path).dropna(subset=required_cols)
        groups = (df['participant_id'].values
                  if 'participant_id' in df.columns else None)
        if groups is not None:
            print(f"  Group split on participant_id "
                  f"({pd.Series(groups).nunique()} participants)")
        le = LabelEncoder()
        y_cls = le.fit_transform(df['label'])
        train_idx, test_idx = _split_indices(df, y_cls, groups)

        X_raw = df[FEATURE_COLS].values.astype(float)
        y_reg = df['sphere'].values
        y_cls_all = y_cls

        tf = fit_transforms(X_raw[train_idx])
        X_train = tf['X_train']
        X_train_scaled = tf['X_train_scaled']
        X_test, X_test_scaled = tf['transform'](X_raw[test_idx])
        y_reg_train, y_reg_test = y_reg[train_idx], y_reg[test_idx]
        y_cls_train, y_cls_test = y_cls_all[train_idx], y_cls_all[test_idx]
        groups_train = groups[train_idx] if groups is not None else None
        groups_test = groups[test_idx] if groups is not None else None
        mode = 'explicit_path'
        save_transforms(tf)

    else:
        # ── Real-only mode (train and test on real data) ──────────────────────
        if TRAIN_ON_REAL:
            real_df = load_real()
            if real_df is None:
                raise FileNotFoundError(
                    f"TRAIN_ON_REAL=True but no real data found at "
                    f"{REAL_DATA_PROCESSED_PATH}. Run load_real_data.py first."
                )

            print(f"\n[Real-only mode]")
            print(f"  Real rows: {len(real_df)}")

            df = real_df.dropna(subset=required_cols)
            print(f"  After dropping rows missing sphere/label: {len(df)} rows")

            groups = (df['participant_id'].values
                      if 'participant_id' in df.columns else None)
            if groups is not None:
                print(f"  Participants: {pd.Series(groups).nunique()} "
                      f"(split grouped by participant_id)")

            le = LabelEncoder()
            y_cls = le.fit_transform(df['label'])

            train_idx, test_idx = _split_indices(df, y_cls, groups)

            X_raw = df[FEATURE_COLS].values.astype(float)
            y_reg = df['sphere'].values

            tf = fit_transforms(X_raw[train_idx])
            X_train = tf['X_train']
            X_train_scaled = tf['X_train_scaled']
            X_test, X_test_scaled = tf['transform'](X_raw[test_idx])
            y_reg_train, y_reg_test = y_reg[train_idx], y_reg[test_idx]
            y_cls_train, y_cls_test = y_cls[train_idx], y_cls[test_idx]
            groups_train = groups[train_idx] if groups is not None else None
            groups_test = groups[test_idx] if groups is not None else None

            n_nan_train = int(np.isnan(X_raw[train_idx]).sum())
            n_nan_test = int(np.isnan(X_raw[test_idx]).sum())
            print(f"  NaN feature cells imputed from train stats: "
                  f"train={n_nan_train}, test={n_nan_test}")

            print(f"  Train: {X_train_scaled.shape}, Test: {X_test_scaled.shape}")
            if groups is not None:
                overlap = set(groups_train) & set(groups_test)
                print(f"  Participant overlap train/test: {len(overlap)} (must be 0)")
                assert len(overlap) == 0, "Participant leakage across split!"
            print(f"  Classes: {list(le.classes_)}")
            print(f"  Train class distribution: {dict(zip(*np.unique(y_cls_train, return_counts=True)))}")
            print(f"  Test class distribution:  {dict(zip(*np.unique(y_cls_test, return_counts=True)))}")
            mode = 'real_only'
            save_transforms(tf)

        # ── Combined or synthetic-only mode ───────────────────────────────────
        else:
            real_df  = load_real() if COMBINE_REAL_AND_SYNTHETIC else None
            synth_df = load_synthetic()

            if real_df is not None:
                # Combined mode: synthetic=train, real=test
                print(f"\n[Combined mode]")
                print(f"  Synthetic rows (train): {len(synth_df)}")
                print(f"  Real rows (test):       {len(real_df)}")

                synth_df = synth_df.dropna(subset=required_cols)
                real_df  = real_df.dropna(subset=required_cols)

                X_train_raw = synth_df[FEATURE_COLS].values.astype(float)
                y_reg_train = synth_df['sphere'].values
                X_test_raw  = real_df[FEATURE_COLS].values.astype(float)
                y_reg_test  = real_df['sphere'].values

                # Fit label encoder on train labels (plus test classes)
                le = LabelEncoder()
                all_labels = pd.concat([synth_df['label'], real_df['label']])
                le.fit(all_labels)
                y_cls_train = le.transform(synth_df['label'])
                y_cls_test  = le.transform(real_df['label'])

                tf = fit_transforms(X_train_raw)
                X_train = tf['X_train']
                X_train_scaled = tf['X_train_scaled']
                X_test, X_test_scaled = tf['transform'](X_test_raw)
                groups_train = None
                groups_test = None
                print(f"  Classes: {list(le.classes_)}")
                mode = 'combined'
                save_transforms(tf)

            else:
                # Synthetic-only mode (original behaviour)
                print(f"\n[Synthetic-only mode]")
                df = synth_df.dropna(subset=required_cols)
                print(f"  Loaded: {len(df)} rows")

                groups = (df['participant_id'].values
                          if 'participant_id' in df.columns else None)
                le = LabelEncoder()
                y_cls = le.fit_transform(df['label'])
                train_idx, test_idx = _split_indices(df, y_cls, groups)

                X_raw = df[FEATURE_COLS].values.astype(float)
                y_reg = df['sphere'].values

                tf = fit_transforms(X_raw[train_idx])
                X_train = tf['X_train']
                X_train_scaled = tf['X_train_scaled']
                X_test, X_test_scaled = tf['transform'](X_raw[test_idx])
                y_reg_train, y_reg_test = y_reg[train_idx], y_reg[test_idx]
                y_cls_train, y_cls_test = y_cls[train_idx], y_cls[test_idx]
                groups_train = groups[train_idx] if groups is not None else None
                groups_test = groups[test_idx] if groups is not None else None
                print(f"  Train: {X_train_scaled.shape}, Test: {X_test_scaled.shape}")
                print(f"  Classes: {list(le.classes_)}")
                mode = 'synthetic_only'
                save_transforms(tf)

    os.makedirs('models', exist_ok=True)
    joblib.dump(le, 'models/label_encoder.pkl')

    splits = {
        'X_train': X_train, 'X_test': X_test,
        'X_train_scaled': X_train_scaled, 'X_test_scaled': X_test_scaled,
        'y_reg_train': y_reg_train, 'y_reg_test': y_reg_test,
        'y_cls_train': y_cls_train, 'y_cls_test': y_cls_test,
        'groups_train': groups_train, 'groups_test': groups_test,
        'feature_cols': FEATURE_COLS,
        'label_encoder_classes': le.classes_.tolist(),
        'mode': mode,
    }
    joblib.dump(splits, 'data/preprocessed_splits.pkl')
    print(f"\nSaved: models/imputer.pkl, models/clip_bounds.pkl, "
          f"models/scaler.pkl, models/label_encoder.pkl, "
          f"data/preprocessed_splits.pkl")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', default=None,
                        help='Explicit path to dataset CSV (overrides config-based loading)')
    args = parser.parse_args()
    preprocess(data_path=args.data)
