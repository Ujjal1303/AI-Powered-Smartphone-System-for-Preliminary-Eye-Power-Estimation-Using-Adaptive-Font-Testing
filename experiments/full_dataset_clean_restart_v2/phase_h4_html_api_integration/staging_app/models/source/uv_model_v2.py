"""
HybridUV2  â€”  custom hybrid stacked model for sphere / myopia prediction
=========================================================================

Why v2 exists
-------------
v1 (UVModel) bakes in near/far views but its experts only see each eye in
isolation, and its non-negative linear meta shrinks toward the mean, so it
never beat a plain RandomForest. Diagnosis on the fixed grouped split showed:

  * the dominant error source is the high-myopia tail (<= -4D: MAE 1.38 D),
    where tree ensembles shrink predictions toward the train mean;
  * inter-eye sphere correlation is 0.983 and every participant in the
    prediction set has BOTH eyes measured -> the fellow eye's *measurements*
    (inputs, never labels) are a strong, leak-free feature;
  * positive-constraint NNLS blending is numerically unstable once those
    correlated fellow-eye features enter the experts.

Architecture
------------
  Features   original 11 + UV gaps + 8 fellow-eye features + 8 own-minus-
             fellow deltas  (median imputed, fitted inside the training fold)

  Level 0    Ridge | ExtraTrees | XGBoost | RandomForest | CatBoost
             trained on the full view; out-of-fold via GroupKFold(groups)
             so both eyes of a participant never straddle a fold

  Level 1    Ridge meta-model on the OOF expert matrix, itself cross-fitted
             (meta OOF) so conformal residuals are honest

  Level 2    sphere      = fused regression (D)
             p_myopia    = logistic head on [fused, tanh(gaps)], OOF-F1
                           threshold
             interval    = split-conformal 90% from cross-fitted residuals
             referral    = near-threshold | wide interval | expert disagreement

Everything is group-aware: pass participant ids as `groups`.

Usage
-----
    from uv_model_v2 import HybridUV2, build_v2_features
    model = HybridUV2().fit(X_train_raw, y_train, groups_train)
    out   = model.predict_full(X_test_raw)   # sphere_pred, lo, hi, p_myopia, refer
"""

import os
import sys
import warnings
import numpy as np
import pandas as pd
import joblib
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor
from sklearn.linear_model import Ridge, LogisticRegression, LinearRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score
from xgboost import XGBRegressor

try:
    from catboost import CatBoostRegressor
    HAS_CATBOOST = True
except ImportError:  # pragma: no cover - catboost is optional at import time
    HAS_CATBOOST = False

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from uv_model import add_uv_features, NEAR, FAR, CTX, GAPS, MYOPIA_CUTOFF  # noqa: E402

BASE = ["near_min_font", "near_accuracy", "near_response_time", "latency_slope",
        "far_min_font", "far_accuracy", "far_response_time", "far_latency_slope"]
FF = ["ff_" + c for c in BASE]
DELTA = ["own_minus_ff_" + c for c in BASE]
FF_DELTA = FF + DELTA

ALL_LEARNERS = ("ridge", "et", "xgb", "rf", "cat")


# â”€â”€ feature engineering â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def build_v2_features(df: pd.DataFrame, use_fellow: bool = True,
                      ff_extra=()) -> pd.DataFrame:
    """UV gaps + (optionally) fellow-eye features and own-minus-fellow deltas.

    Fellow-eye values are looked up from `df` itself.  Both eyes of a
    participant always travel together (grouped splits / same visit), so the
    lookup never crosses a train/test boundary; rows whose fellow eye is
    absent (11 single-eye rows in the labeled set) get NaN and are imputed
    from training medians inside `fit`.
    """
    d = add_uv_features(df)
    if not use_fellow:
        return d
    ff_base = list(BASE) + [c for c in ff_extra if c in d.columns]
    agg = d.groupby(["participant_id", "eye"])[ff_base].mean()
    for c in ff_base:
        fellow = []
        for pid, eye in zip(d["participant_id"], d["eye"]):
            oeye = "left" if eye == "right" else "right"
            fellow.append(agg.loc[(pid, oeye), c] if (pid, oeye) in agg.index
                          else np.nan)
        d["ff_" + c] = fellow
        if c in BASE:
            d["own_minus_ff_" + c] = d[c] - d["ff_" + c]
    return d


def v2_feature_cols(use_fellow: bool = True, use_deltas: bool = True,
                    extra_cols=(), extra_ff: bool = False) -> list:
    cols = NEAR + FAR + CTX + GAPS + list(extra_cols)
    if use_fellow:
        cols = cols + FF
        if extra_ff:
            cols = cols + ["ff_" + c for c in extra_cols]
        if use_deltas:
            cols = cols + DELTA
    return cols


# â”€â”€ level-0 learners â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def make_learner(name: str, seed: int):
    if name == "ridge":
        return make_pipeline(StandardScaler(), Ridge(alpha=3.0))
    if name == "et":
        return ExtraTreesRegressor(n_estimators=300, min_samples_leaf=1,
                                   max_features=0.7, random_state=seed, n_jobs=-1)
    if name == "xgb":
        return XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05,
                            subsample=0.8, colsample_bytree=0.8, reg_lambda=5.0,
                            min_child_weight=1, random_state=seed, n_jobs=-1,
                            verbosity=0)
    if name == "rf":
        return RandomForestRegressor(n_estimators=200, max_features="sqrt",
                                     random_state=seed, n_jobs=-1)
    if name == "cat":
        if not HAS_CATBOOST:
            raise RuntimeError("catboost not installed")
        return CatBoostRegressor(iterations=300, depth=4, learning_rate=0.05,
                                 l2_leaf_reg=5.0, random_seed=seed,
                                 verbose=False, allow_writing_files=False)
    if name == "hgb":
        from sklearn.ensemble import HistGradientBoostingRegressor
        return HistGradientBoostingRegressor(
            loss="absolute_error", max_iter=300, learning_rate=0.05,
            max_leaf_nodes=31, l2_regularization=1.0, random_state=seed)
    if name == "xgbh":
        return XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05,
                            subsample=0.8, colsample_bytree=0.8, reg_lambda=5.0,
                            objective="reg:pseudohubererror", delta=1.0,
                            random_state=seed, n_jobs=-1, verbosity=0)
    raise ValueError(f"unknown learner {name!r}")


def _tail_weights(y: np.ndarray, lo=-7.5, hi=0.01, cap=5.0) -> np.ndarray:
    """Inverse-frequency weights over sphere bins (rare deep-myopia upweighted)."""
    edges = np.array([-7.5, -4.0, -2.5, -1.0, 0.01])
    bi = np.clip(np.searchsorted(edges, y, side="right") - 1, 0, len(edges) - 2)
    cnt = np.bincount(bi, minlength=len(edges) - 1).astype(float)
    cnt[cnt == 0] = 1.0
    return np.clip(cnt.max() / cnt[bi], 1.0, cap)


# â”€â”€ model â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
class HybridUV2(BaseEstimator, RegressorMixin):
    """Group-aware hybrid stack with fellow-eye features and conformal heads."""

    def __init__(self, n_splits=5, random_state=42, interval=0.92,
                 learners=ALL_LEARNERS, use_fellow=True, use_deltas=True,
                 extra_cols=(), extra_ff=False, meta_alpha=1.0,
                 meta_kind="ridge", tail_weight=False, band=0.15,
                 referral_width=1.5, disagree_quantile=0.90):
        self.n_splits = n_splits
        self.random_state = random_state
        self.interval = interval
        self.learners = tuple(learners)
        self.use_fellow = use_fellow
        self.use_deltas = use_deltas
        self.extra_cols = tuple(extra_cols)
        self.extra_ff = extra_ff
        self.meta_alpha = meta_alpha
        self.meta_kind = meta_kind
        self.tail_weight = tail_weight
        self.band = band
        self.referral_width = referral_width
        self.disagree_quantile = disagree_quantile

    # â”€â”€ helpers â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    def _prepare(self, X: pd.DataFrame, fit: bool) -> np.ndarray:
        d = build_v2_features(X, use_fellow=self.use_fellow,
                              ff_extra=self.extra_cols if self.extra_ff else ())
        cols = v2_feature_cols(self.use_fellow, self.use_deltas,
                               self.extra_cols, self.extra_ff)
        M = d[cols].values.astype(float)
        if fit:
            self.med_ = np.nanmedian(M, axis=0)
            self.med_[np.isnan(self.med_)] = 0.0
            self.feature_cols_ = cols
        M = np.where(np.isnan(M), self.med_, M)
        return M

    def _fit_learner(self, name, X, y, w=None):
        m = make_learner(name, self.random_state)
        if w is None:
            m.fit(X, y)
        else:
            try:
                m.fit(X, y, sample_weight=w)
            except TypeError:
                m.fit(X, y)
        return m

    # â”€â”€ fit â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    def fit(self, X: pd.DataFrame, y, groups):
        X = X.reset_index(drop=True)
        y = np.asarray(y, float)
        groups, _ = pd.factorize(np.asarray(groups, dtype=object))
        M = self._prepare(X, fit=True)
        w = _tail_weights(y) if self.tail_weight else None

        n_groups = len(np.unique(groups))
        k = min(self.n_splits, n_groups)
        cv = list(GroupKFold(n_splits=k).split(M, y, groups))
        names = list(self.learners)

        # Level 0: out-of-fold expert predictions (group-aware)
        P_oof = np.zeros((len(X), len(names)))
        for j, nm in enumerate(names):
            for tr, va in cv:
                m = self._fit_learner(nm, M[tr], y[tr],
                                      None if w is None else w[tr])
                P_oof[va, j] = m.predict(M[va])

        # Level 0: refit on all rows for inference
        self.learners_ = {nm: self._fit_learner(nm, M, y, w) for nm in names}
        self.expert_names_ = names

        # Level 1: meta model, cross-fitted so fused_oof is honest
        def meta_model():
            if self.meta_kind == "ols":
                return LinearRegression()
            return Ridge(alpha=self.meta_alpha)

        fused_oof = np.zeros(len(X))
        for tr, va in cv:
            mm = meta_model().fit(P_oof[tr], y[tr])
            fused_oof[va] = mm.predict(P_oof[va])
        self.meta_ = meta_model().fit(P_oof, y)

        # Level 2a: myopia head on cross-fitted fusion + gaps
        z = (y <= MYOPIA_CUTOFF).astype(int)
        self.has_cls_ = z.min() != z.max()
        if self.has_cls_:
            duv = add_uv_features(X)
            H = np.column_stack([
                fused_oof,
                np.tanh(duv["uv_acc_gap"].values),
                np.tanh(duv["uv_font_gap"].values),
            ])
            self.head_med_ = np.nanmedian(H, axis=0)
            self.head_med_[np.isnan(self.head_med_)] = 0.0
            H = np.where(np.isnan(H), self.head_med_, H)
            self.cls_ = LogisticRegression(C=1.0, max_iter=1000).fit(H, z)
            p_oof = self.cls_.predict_proba(H)[:, 1]
            ths = np.linspace(0.2, 0.8, 61)
            f1s = [f1_score(z, (p_oof >= t).astype(int), average="macro")
                   for t in ths]
            self.threshold_ = float(ths[int(np.argmax(f1s))])

        # Level 2b: split-conformal 90% interval from cross-fitted residuals
        res = np.abs(y - fused_oof)
        n = len(res)
        q = min(1.0, np.ceil((n + 1) * self.interval) / n)
        self.conformal_q_ = float(np.quantile(res, q))
        self.disagree_thr_ = float(np.quantile(P_oof.std(axis=1),
                                               self.disagree_quantile))
        self.oof_ = {"fused": fused_oof, "experts": P_oof, "y": y}
        return self

    # â”€â”€ predict â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    def _expert_matrix(self, M: np.ndarray) -> np.ndarray:
        return np.column_stack([self.learners_[nm].predict(M)
                                for nm in self.expert_names_])

    def predict(self, X: pd.DataFrame):
        M = self._prepare(X.reset_index(drop=True), fit=False)
        return self.meta_.predict(self._expert_matrix(M))

    def predict_full(self, X: pd.DataFrame) -> pd.DataFrame:
        X = X.reset_index(drop=True)
        M = self._prepare(X, fit=False)
        P = self._expert_matrix(M)
        sphere = self.meta_.predict(P)
        out = pd.DataFrame({"sphere_pred": sphere})
        out["lo"] = sphere - self.conformal_q_
        out["hi"] = sphere + self.conformal_q_
        out["expert_sd"] = P.std(axis=1)
        d = build_v2_features(X, use_fellow=self.use_fellow)
        if self.has_cls_:
            H = np.column_stack([sphere,
                                 np.tanh(d["uv_acc_gap"].values),
                                 np.tanh(d["uv_font_gap"].values)])
            H = np.where(np.isnan(H), self.head_med_, H)
            out["p_myopia"] = self.cls_.predict_proba(H)[:, 1]
            out["label"] = np.where(out["p_myopia"] >= self.threshold_,
                                    "myopia", "normal")
            unsure = (out["p_myopia"] - self.threshold_).abs() < self.band
        else:
            out["p_myopia"] = np.nan
            out["label"] = "normal"
            unsure = pd.Series(False, index=out.index)
        wide = pd.Series(self.conformal_q_ > self.referral_width,
                         index=out.index)
        disagree = out["expert_sd"] > self.disagree_thr_
        out["refer"] = unsure | wide | disagree
        return out

    def save(self, path="models/uv_model_v2.pkl"):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        joblib.dump(self, path)
