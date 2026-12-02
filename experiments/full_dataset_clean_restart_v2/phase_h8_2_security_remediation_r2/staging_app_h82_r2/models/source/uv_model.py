"""
UV Model  (Unified Vision model)
================================
A hybrid model for refractive-error screening, designed around the dual-distance
protocol (near 40 cm / far 80 cm).

Why a new architecture
----------------------
Myopia shows up as FAR degradation, hyperopia/presbyopia as NEAR degradation.
A single model on a flat 11-feature vector has to rediscover that structure from
~230 rows. UV bakes it in:

  Level 0  VIEW EXPERTS     three views of the data, each with 3 learner families
           near view   (near_* + age context)   Ridge | ExtraTrees | XGBoost
           far view    (far_*  + age context)   Ridge | ExtraTrees | XGBoost
           full view   (all + UV gap features)  Ridge | ExtraTrees | XGBoost
           -> 9 out-of-fold sphere estimates (linear + bagged + boosted = "hybrid")

  Level 1  FUSION           non-negative blend of the 9 experts (stable on ~230 rows).
           Optional context gate (use_gate=True): fusion weights also depend on
           age and the near-far accuracy/font gaps. It overfit at this sample
           size in testing, so it is OFF by default.

  Level 2  HEADS
           sphere      fused regression estimate (D)
           p_myopia    logistic head on the fused estimate + accuracy gap
           interval    split-conformal 90% interval from out-of-fold residuals
           referral    classifier probability near its threshold, interval wider
                       than the referral threshold, or unusually high expert
                       disagreement (top 10% of out-of-fold disagreement)

Everything is out-of-fold and GROUP-aware: pass participant ids as `groups` so
both eyes of one person are never split across train and validation folds.

Usage
-----
    python src/uv_model.py                 # grouped evaluation vs baselines
    python src/uv_model.py --show-leak     # also show row-level split inflation
"""

import os
import sys
import argparse
import warnings
import numpy as np
import pandas as pd
import joblib
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge, LogisticRegression, LinearRegression
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (mean_absolute_error, r2_score, accuracy_score,
                             f1_score, roc_auc_score)
from xgboost import XGBRegressor

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

NEAR = ["near_min_font", "near_accuracy", "near_response_time", "latency_slope"]
FAR = ["far_min_font", "far_accuracy", "far_response_time", "far_latency_slope"]
CTX = ["age", "cs_factor", "A_max"]
GAPS = ["uv_acc_gap", "uv_font_gap", "uv_rt_gap", "uv_slope_gap"]
MYOPIA_CUTOFF = -0.50


def add_uv_features(df: pd.DataFrame) -> pd.DataFrame:
    """Far-minus-near contrasts. Positive acc/font gap = far worse than near (myopia-like)."""
    d = df.copy()
    d["uv_acc_gap"] = d["near_accuracy"] - d["far_accuracy"]
    d["uv_font_gap"] = d["far_min_font"] - d["near_min_font"]
    d["uv_rt_gap"] = d["far_response_time"] - d["near_response_time"]
    d["uv_slope_gap"] = d["far_latency_slope"] - d["latency_slope"]
    return d


def _learners(seed):
    return {
        "ridge": lambda: make_pipeline(StandardScaler(), Ridge(alpha=3.0)),
        "et": lambda: ExtraTreesRegressor(
            n_estimators=300, min_samples_leaf=1, max_features=0.7,
            random_state=seed, n_jobs=-1),
        "xgb": lambda: XGBRegressor(
            n_estimators=250, max_depth=4, learning_rate=0.05, subsample=0.8,
            colsample_bytree=0.8, reg_lambda=5.0, min_child_weight=1,
            random_state=seed, n_jobs=-1, verbosity=0),
    }


class UVModel(BaseEstimator, RegressorMixin):
    def __init__(self, n_splits=5, random_state=42, interval=0.90,
                 referral_width=1.5, disagreement_sd=0.75, meta_alpha=0.3,
                 band=0.15, use_gate=False, disagree_quantile=0.90):
        self.n_splits = n_splits
        self.random_state = random_state
        self.interval = interval
        self.referral_width = referral_width
        self.disagreement_sd = disagreement_sd
        self.meta_alpha = meta_alpha
        self.band = band
        self.use_gate = use_gate
        self.disagree_quantile = disagree_quantile

    # ── views ────────────────────────────────────────────────────────────────
    @property
    def views_(self):
        return {"near": NEAR + CTX, "far": FAR + CTX, "full": NEAR + FAR + CTX + GAPS}

    def _expert_names(self):
        return [f"{v}_{l}" for v in self.views_ for l in _learners(0)]

    def _gate(self, X):
        g = np.column_stack([
            (X["age"].values - self.age_mu_) / self.age_sd_,
            np.tanh(X["uv_acc_gap"].values),
            np.tanh(X["uv_font_gap"].values / (self.font_gap_sd_ + 1e-9)),
        ])
        return g

    def _make_meta(self):
        if self.use_gate:
            return Ridge(alpha=self.meta_alpha)
        return LinearRegression(positive=True)   # convex-style non-negative blend

    def _meta_design(self, P, X):
        if not self.use_gate:
            return P
        G = self._gate(X)
        inter = [P * G[:, [k]] for k in range(G.shape[1])]
        return np.hstack([P] + inter)

    # ── fit ──────────────────────────────────────────────────────────────────
    def fit(self, X: pd.DataFrame, y, groups):
        X = add_uv_features(X).reset_index(drop=True)
        y = np.asarray(y, float)
        groups = np.asarray(groups)
        self.age_mu_, self.age_sd_ = X["age"].mean(), X["age"].std() + 1e-9
        self.font_gap_sd_ = X["uv_font_gap"].std()
        n_groups = len(np.unique(groups))
        k = min(self.n_splits, n_groups)
        cv = list(GroupKFold(n_splits=k).split(X, y, groups))
        names = self._expert_names()

        # Level 0: out-of-fold expert predictions
        P_oof = np.zeros((len(X), len(names)))
        for j, name in enumerate(names):
            view, lrn = name.rsplit("_", 1)
            cols = self.views_[view]
            for tr, va in cv:
                m = _learners(self.random_state)[lrn]()
                m.fit(X.loc[tr, cols], y[tr])
                P_oof[va, j] = m.predict(X.loc[va, cols])

        # Level 0: refit each expert on all training rows (used at inference)
        self.experts_ = {}
        for name in names:
            view, lrn = name.rsplit("_", 1)
            m = _learners(self.random_state)[lrn]()
            m.fit(X[self.views_[view]], y)
            self.experts_[name] = m

        # Level 1: context-gated fusion, itself evaluated out-of-fold
        D_oof = self._meta_design(P_oof, X)
        fused_oof = np.zeros(len(X))
        for tr, va in cv:
            mm = self._make_meta().fit(D_oof[tr], y[tr])
            fused_oof[va] = mm.predict(D_oof[va])
        self.meta_ = self._make_meta().fit(D_oof, y)

        # Level 2a: myopia head
        z = (y <= MYOPIA_CUTOFF).astype(int)
        self.has_cls_ = z.min() != z.max()
        if self.has_cls_:
            H = np.column_stack([fused_oof, np.tanh(X["uv_acc_gap"].values)])
            self.cls_ = LogisticRegression(C=1.0, max_iter=1000).fit(H, z)
            p_oof = self.cls_.predict_proba(H)[:, 1]
            ths = np.linspace(0.2, 0.8, 61)
            f1s = [f1_score(z, (p_oof >= t).astype(int), average="macro") for t in ths]
            self.threshold_ = float(ths[int(np.argmax(f1s))])

        # Level 2b: split-conformal interval from out-of-fold residuals
        res = np.abs(y - fused_oof)
        n = len(res)
        q = min(1.0, np.ceil((n + 1) * self.interval) / n)
        self.conformal_q_ = float(np.quantile(res, q))
        self.disagree_thr_ = float(np.quantile(P_oof.std(axis=1), self.disagree_quantile))
        self.oof_ = {"fused": fused_oof, "experts": P_oof, "y": y}
        self.expert_names_ = names
        return self

    # ── predict ──────────────────────────────────────────────────────────────
    def _expert_matrix(self, X):
        return np.column_stack([
            self.experts_[n].predict(X[self.views_[n.rsplit("_", 1)[0]]])
            for n in self.expert_names_
        ])

    def predict(self, X: pd.DataFrame):
        X = add_uv_features(X).reset_index(drop=True)
        P = self._expert_matrix(X)
        return self.meta_.predict(self._meta_design(P, X))

    def predict_full(self, X: pd.DataFrame) -> pd.DataFrame:
        X = add_uv_features(X).reset_index(drop=True)
        P = self._expert_matrix(X)
        sphere = self.meta_.predict(self._meta_design(P, X))
        out = pd.DataFrame({"sphere_pred": sphere})
        out["lo"] = sphere - self.conformal_q_
        out["hi"] = sphere + self.conformal_q_
        out["expert_sd"] = P.std(axis=1)
        if self.has_cls_:
            H = np.column_stack([sphere, np.tanh(X["uv_acc_gap"].values)])
            out["p_myopia"] = self.cls_.predict_proba(H)[:, 1]
            out["label"] = np.where(out["p_myopia"] >= self.threshold_, "myopia", "normal")
        # refer when the classifier is near its threshold, the interval is wider than
        # the referral threshold, or the experts disagree
        if self.has_cls_:
            unsure = (out["p_myopia"] - self.threshold_).abs() < self.band
        else:
            unsure = pd.Series(False, index=out.index)
        wide = self.conformal_q_ > self.referral_width
        disagree = out["expert_sd"] > self.disagree_thr_
        out["refer"] = unsure | wide | disagree
        return out

    def save(self, path="models/uv_model.pkl"):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        joblib.dump(self, path)


# ── evaluation ───────────────────────────────────────────────────────────────
def load(path="data/real_participants_processed.csv"):
    """Load rows with a known target; apply the saved train-fitted imputer
    (fit in preprocess.py on the training partition only) so NaN features
    (e.g. latency slopes with < 2 RT points) are filled without dropping
    rows and without using the true target class."""
    df = pd.read_csv(path)
    df = df.dropna(subset=["sphere", "participant_id"]).reset_index(drop=True)
    feat = NEAR + FAR + CTX  # same order as FEATURE_COLS
    imputer_path = "models/imputer.pkl"
    if os.path.exists(imputer_path):
        imputer = joblib.load(imputer_path)
        df[feat] = imputer.transform(df[feat])
        print(f"Applied saved train-fitted imputer to {len(df)} rows "
              f"({imputer_path})")
    else:
        before = len(df)
        df = df.dropna(subset=feat).reset_index(drop=True)
        print(f"WARNING: {imputer_path} not found — dropped "
              f"{before - len(df)} NaN rows. Run preprocess.py first.")
    return df


def _score(name, y, pred, ycls=None, prob=None, lab=None):
    row = {"model": name, "MAE": mean_absolute_error(y, pred), "R2": r2_score(y, pred)}
    if lab is not None:
        row["Acc"] = accuracy_score(ycls, lab)
        row["F1"] = f1_score(ycls, lab, average="weighted")
    if prob is not None:
        row["AUC"] = roc_auc_score(ycls, prob)
    return row


def baselines(Xtr, ytr, Xte, seed):
    cols = NEAR + FAR + CTX
    out = {}
    out["Ridge"] = make_pipeline(StandardScaler(), Ridge(alpha=3.0)).fit(Xtr[cols], ytr).predict(Xte[cols])
    out["RandomForest"] = RandomForestRegressor(300, random_state=seed, n_jobs=-1).fit(Xtr[cols], ytr).predict(Xte[cols])
    out["XGBoost"] = XGBRegressor(n_estimators=200, max_depth=6, learning_rate=0.1,
                                  random_state=seed, verbosity=0).fit(Xtr[cols], ytr).predict(Xte[cols])
    return out


def main(show_leak=False, reps=5, seed=42):
    df = load()
    print(f"{len(df)} rows, {df.participant_id.nunique()} participants")
    rows, cov, refer = [], [], []
    for r in range(reps):
        gss = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=seed + r)
        tr, te = next(gss.split(df, groups=df.participant_id))
        Xtr, Xte = df.iloc[tr], df.iloc[te]
        ytr, yte = Xtr.sphere.values, Xte.sphere.values
        zte = (yte <= MYOPIA_CUTOFF).astype(int)

        uv = UVModel(random_state=seed).fit(Xtr, ytr, Xtr.participant_id)
        o = uv.predict_full(Xte)
        rows.append({"rep": r, **_score("UV Model", yte, o.sphere_pred, zte,
                                        o.p_myopia, (o.label == "myopia").astype(int))})
        cov.append(((yte >= o.lo) & (yte <= o.hi)).mean())
        refer.append(o.refer.mean())
        for n, p in baselines(Xtr, ytr, Xte, seed).items():
            lab = (p <= MYOPIA_CUTOFF).astype(int)
            rows.append({"rep": r, **_score(n, yte, p, zte, -p, lab)})

    res = pd.DataFrame(rows)
    summ = res.groupby("model").agg(["mean", "std"]).drop(columns="rep")
    summ.columns = [f"{a}_{b}" for a, b in summ.columns]
    print(f"\nGROUPED evaluation (held-out participants, {reps} repeats)")
    print(summ.round(3).to_string())
    print(f"\nUV 90% interval coverage: {np.mean(cov):.3f}   referral rate: {np.mean(refer):.3f}")

    if show_leak:
        accs = []
        for r in range(reps):
            tr, te = train_test_split(np.arange(len(df)), test_size=0.25, random_state=seed + r,
                                      stratify=(df.sphere <= MYOPIA_CUTOFF))
            p = baselines(df.iloc[tr], df.sphere.values[tr], df.iloc[te], seed)["XGBoost"]
            accs.append((mean_absolute_error(df.sphere.values[te], p), r2_score(df.sphere.values[te], p)))
        a = np.array(accs).mean(0)
        print(f"\nROW-LEVEL split (both eyes can straddle train/test): XGBoost MAE={a[0]:.3f} R2={a[1]:.3f}")

    os.makedirs("results", exist_ok=True)
    res.to_csv("results/uv_model_results.csv", index=False)
    final = UVModel(random_state=seed).fit(df, df.sphere.values, df.participant_id)
    final.save()
    print("\nSaved: results/uv_model_results.csv, models/uv_model.pkl")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--show-leak", action="store_true")
    ap.add_argument("--reps", type=int, default=5)
    a = ap.parse_args()
    main(show_leak=a.show_leak, reps=a.reps)
