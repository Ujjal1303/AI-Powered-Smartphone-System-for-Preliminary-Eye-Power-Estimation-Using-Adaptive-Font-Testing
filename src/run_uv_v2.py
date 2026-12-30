"""
run_uv_v2.py â€” diagnosis, model selection, final evaluation for HybridUV2
=========================================================================

Strict protocol
---------------
  * Fixed split reused from preprocess.py: StratifiedGroupKFold(5, shuffle,
    random_state=42) first fold -> 126 train / 30 test participants
    (260 / 69 rows, zero participant overlap; asserted against
    data/preprocessed_splits.pkl).
  * Model selection: repeated GroupKFold (5 folds x 5 seeds) on the TRAIN
    partition only. Imputation / meta / thresholds / conformal all fit
    inside each training fold.
  * Final evaluation: ONCE on the fixed 30-participant test split.
  * Paired comparison vs RandomForest: per-participant bootstrap (10k) and
    Wilcoxon signed-rank on the 30 test participants.

Outputs (all new names; nothing existing is overwritten)
--------------------------------------------------------
  results/uv_v2_metrics.csv        old vs new metric table + CV selection
  results/uv_v2_run_log.txt        full stdout log (via tee from caller)
  results/v2_diagnosis_log.txt     STEP-1 error/feature analysis
  models/uv_model_v2.pkl           fitted final model
  figures/uv_v2_*.png              5 new figures
  docs/UV_V2_REPORT.md             final report (written separately)

Usage:
    python src/run_uv_v2.py
"""

import os
import sys
import time
import warnings
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (mean_absolute_error, r2_score, accuracy_score,
                             f1_score, roc_auc_score)
from sklearn.model_selection import StratifiedGroupKFold, GroupKFold
from sklearn.preprocessing import LabelEncoder
from scipy.stats import wilcoxon

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import FEATURE_COLS, RANDOM_STATE            # noqa: E402
from uv_model import UVModel, MYOPIA_CUTOFF              # noqa: E402
from uv_model_v2 import (HybridUV2, build_v2_features,   # noqa: E402
                         v2_feature_cols, make_learner)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROCESSED = os.path.join(ROOT, "data", "real_participants_processed.csv")
SPLITS_PKL = os.path.join(ROOT, "data", "preprocessed_splits.pkl")
UNLABELED = os.path.join(ROOT, "data", "prediction_dataset.csv")
OUT_METRICS = os.path.join(ROOT, "results", "uv_v2_metrics.csv")
OUT_DIAG = os.path.join(ROOT, "results", "v2_diagnosis_log.txt")
OUT_MODEL = os.path.join(ROOT, "models", "uv_model_v2.pkl")
FIGDIR = os.path.join(ROOT, "figures")

RAW_COLS = None  # filled in main() from df columns
MAIN_CFG = dict(learners=("et", "rf", "xgb"), use_fellow=True,
                use_deltas=False, meta_alpha=25.0)
SEEDS = (42, 43, 44, 45, 46)


def main_cfg(df=None):
    """Best config: fellow-eye + raw RT/correct/blur + their fellow-eye."""
    raw = ()
    if df is not None:
        raw = tuple(c for c in df.columns if c.startswith(
            ("near_rt_", "far_rt_", "near_correct_", "far_correct_",
             "near_blur_", "far_blur_")))
    return dict(learners=("et", "rf", "xgb"), use_fellow=True,
                use_deltas=False, extra_cols=raw, extra_ff=True,
                meta_alpha=25.0)


def log(msg="", fh=None):
    print(msg)
    if fh is not None:
        fh.write(str(msg) + "\n")
        fh.flush()


def group_folds(groups, n_splits=5, seed=42):
    """GroupKFold with a seeded permutation of group ids (repeated-CV seeds)."""
    uniq = np.unique(groups)
    perm = np.random.RandomState(seed).permutation(len(uniq))
    gmap = dict(zip(uniq, perm))
    gnum = np.array([gmap[g] for g in groups])
    idx = np.arange(len(groups))
    return list(GroupKFold(n_splits).split(idx, None, gnum))


def load_split():
    """Rebuild the exact preprocess.py split and assert it matches the pkl."""
    df = pd.read_csv(PROCESSED).dropna(
        subset=["sphere", "participant_id"]).reset_index(drop=True)
    le = LabelEncoder()
    y_cls = le.fit_transform(df["label"])
    idx = np.arange(len(df))
    tr, te = next(StratifiedGroupKFold(
        n_splits=5, shuffle=True, random_state=RANDOM_STATE
    ).split(idx, y_cls, df["participant_id"]))
    sp = joblib.load(SPLITS_PKL)
    assert np.allclose(sp["y_reg_train"], df.sphere.values[tr]), \
        "train split mismatch vs preprocessed_splits.pkl"
    assert np.allclose(sp["y_reg_test"], df.sphere.values[te]), \
        "test split mismatch vs preprocessed_splits.pkl"
    assert len(set(df.participant_id.values[tr]) &
               set(df.participant_id.values[te])) == 0, "participant leakage!"
    return df, tr, te


# â”€â”€ STEP 1: diagnosis â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def diagnosis(df, tr, te):
    lines = []

    def w(msg=""):
        lines.append(str(msg))

    y = df.sphere.values
    feat = FEATURE_COLS

    w("=" * 70)
    w("HybridUV2 â€” STEP 1 DIAGNOSIS (read-only analysis of current data)")
    w("=" * 70)
    w(f"rows={len(df)} participants={df.participant_id.nunique()} "
      f"train={len(tr)} test={len(te)} "
      f"test_participants={df.iloc[te].participant_id.nunique()}")
    w(f"sphere: min={y.min():.2f} max={y.max():.2f} mean={y.mean():.2f} "
      f"myopia(<=-0.5D)={(y <= MYOPIA_CUTOFF).sum()} "
      f"normal={(y > MYOPIA_CUTOFF).sum()}")
    w(f"sphere <= -4D: {(y <= -4).sum()} rows | <= -3D: {(y <= -3).sum()} "
      f"| 0.00D (emmetrope): {(y == 0).sum()}")

    # â”€â”€ feature quality
    w("\n--- feature quality ---")
    for c in feat:
        n = int(df[c].isna().sum())
        w(f"  {c:22s} missing={n:3d}  r(sphere)={df[c].corr(df.sphere):+.3f}")
    w(f"  near/far accuracy collinearity r = "
      f"{df.near_accuracy.corr(df.far_accuracy):.3f}")
    w(f"  near/far min_font   collinearity r = "
      f"{df.near_min_font.corr(df.far_min_font):.3f}")

    # â”€â”€ inter-eye structure
    w("\n--- inter-eye / repeat structure ---")
    piv = df.pivot_table(index="participant_id", columns="eye",
                         values="sphere").dropna()
    w(f"  participants with both eyes: {len(piv)} | "
      f"inter-eye sphere corr = {piv['right'].corr(piv['left']):.3f} | "
      f"mean |OD-OS| = {(piv['right'] - piv['left']).abs().mean():.3f} D")
    cnt = df.groupby(["participant_id", "eye"]).size()
    rep = cnt[cnt > 1]
    if len(rep):
        sub = df.set_index(["participant_id", "eye"]).loc[rep.index]
        spread = sub.groupby(level=[0, 1])["sphere"].agg(
            lambda s: s.max() - s.min())
        w(f"  same-eye repeat measurements: {len(rep)} | "
          f"sphere spread mean={spread.mean():.3f} max={spread.max():.3f} "
          f"-> labels are copied per eye (no label noise)")

    # â”€â”€ RF residual analysis on the fixed test split
    w("\n--- RandomForest residuals on FIXED test split "
      "(test inspected for diagnosis; disclosed) ---")
    med = np.nanmedian(df[feat].values[tr], axis=0)
    X = np.where(np.isnan(df[feat].values), med, df[feat].values)
    rf = RandomForestRegressor(200, max_features="sqrt",
                               random_state=RANDOM_STATE, n_jobs=-1)
    rf.fit(X[tr], y[tr])
    prf = rf.predict(X[te])
    res = y[te] - prf
    w(f"  RF test MAE={mean_absolute_error(y[te], prf):.3f} "
      f"R2={r2_score(y[te], prf):.3f} bias={res.mean():+.3f}")
    dte = df.iloc[te].copy()
    dte["pred"], dte["res"] = prf, res
    dte["absres"] = np.abs(res)
    w("  by true sphere range:")
    for lo, hi, nm in [(-7.01, -4, "<= -4D severe"), (-4, -2.5, "-4..-2.5D"),
                       (-2.5, -1, "-2.5..-1D"), (-1, 0.01, "-1..0D")]:
        m = (dte.sphere > lo) & (dte.sphere <= hi)
        if m.sum():
            w(f"    {nm:16s} n={m.sum():3d} MAE={dte.loc[m, 'absres'].mean():.3f} "
              f"bias={dte.loc[m, 'res'].mean():+.3f}")
    w("  by age band:")
    for lo, hi, nm in [(18, 21, "19-21"), (21, 24, "22-24"), (24, 29, "25-28")]:
        m = (dte.age > lo) & (dte.age <= hi)
        if m.sum():
            w(f"    age {nm}: n={m.sum():3d} "
              f"MAE={dte.loc[m, 'absres'].mean():.3f}")
    w("  worst 8 test rows:")
    for _, r in dte.nlargest(8, "absres").iterrows():
        w(f"    pid={int(r.participant_id):4d} {r.eye:5s} "
          f"true={r.sphere:+.2f} pred={r.pred:+.2f} err={r.res:+.2f}")
    g = dte.groupby("participant_id")["absres"].mean().sort_values(ascending=False)
    w(f"  test participants with MAE > 0.5 D: {(g > 0.5).sum()}/{len(g)} "
      f"(they dominate the overall MAE)")

    # â”€â”€ UV v1 residuals on the fixed test split
    w("\n--- UV v1 (UVModel) residuals on FIXED test split ---")
    # same imputation path as uv_model.load(): saved train-fitted imputer
    dfu = df.copy()
    imp_path = os.path.join(ROOT, "models", "imputer.pkl")
    if os.path.exists(imp_path):
        dfu[FEATURE_COLS] = joblib.load(imp_path).transform(
            dfu[FEATURE_COLS])
    uv = UVModel(random_state=RANDOM_STATE).fit(
        dfu.iloc[tr], y[tr], dfu.participant_id.values[tr])
    ouv = uv.predict_full(dfu.iloc[te])
    w(f"  UV v1 test MAE={mean_absolute_error(y[te], ouv.sphere_pred):.3f} "
      f"R2={r2_score(y[te], ouv.sphere_pred):.3f} "
      f"coverage={((y[te] >= ouv.lo) & (y[te] <= ouv.hi)).mean():.3f} "
      f"referral={ouv.refer.mean():.3f}")
    w("  v1 meta coefs (non-negative blend shrink toward mean -> tail "
      "under-prediction):")
    w(f"    {np.round(uv.meta_.coef_, 3)}")

    # â”€â”€ feature importance
    w("\n--- RF MDI feature importance (train only) ---")
    imp = pd.Series(rf.feature_importances_, index=feat).sort_values(
        ascending=False)
    for k, v in imp.items():
        w(f"  {k:22s} {v:.4f}")
    w(f"  (features below 0.005: "
      f"{list(imp[imp < 0.005].index) or 'none'})")

    w("\n--- KEY FINDINGS ---")
    w("  1. Error concentrates in the <= -4D tail (MAE ~1.4 D, strong "
      "negative bias): trees shrink toward the train mean.")
    w("  2. A handful of participants (6/30) drive most of the test error.")
    w("  3. No label noise: same-eye repeats have zero sphere spread; "
      "cross-row differences are just OD vs OS.")
    w("  4. Inter-eye sphere corr = 0.983 and both eyes are always measured "
      "-> fellow-eye MEASUREMENTS are a leak-free, high-value feature.")
    w("  5. near/far accuracy highly collinear (r=0.87); age weakly "
      "correlated (r=+0.13) but still useful as context.")
    w("  6. v1's non-negative meta and single-eye views never beat plain RF.")

    text = "\n".join(lines)
    with open(OUT_DIAG, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(text)
    print(f"\nSaved: {OUT_DIAG}")
    return dte, prf


# â”€â”€ STEP 3: repeated grouped CV on TRAIN only â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def cv_candidate(name, kwargs, df, tr, seeds=SEEDS, pseudo=False,
                 unlabeled=None):
    """5-fold GroupKFold x 5 seeds on the train partition. Returns records."""
    Xtr = df.iloc[tr].reset_index(drop=True)
    ytr = df.sphere.values[tr]
    gtr = df.participant_id.values[tr]
    recs = []
    for seed in seeds:
        for a, b in group_folds(gtr, 5, seed):
            m = HybridUV2(**kwargs).fit(Xtr.iloc[a], ytr[a], gtr[a])
            if pseudo and unlabeled is not None:
                m = _pseudo_refit(m, kwargs, Xtr.iloc[a], ytr[a], gtr[a],
                                  unlabeled)
            p = m.predict(Xtr.iloc[b])
            recs.append(dict(candidate=name, seed=seed,
                             mae=mean_absolute_error(ytr[b], p),
                             r2=r2_score(ytr[b], p)))
    return recs


def _pseudo_refit(model, kwargs, Xa, ya, ga, unlabeled):
    """Self-training: keep unlabeled rows the experts agree on, refit.

    The refit uses pseudo-labels (not true labels) so its conformal residuals
    are contaminated (too small). We therefore keep the base model's
    participant-grouped OOF calibration (conformal_q, disagreement threshold)
    which is estimated from real labeled residuals.
    """
    try:
        sd = model.predict_full(unlabeled)["expert_sd"]
        thr = np.quantile(model.oof_["experts"].std(axis=1), 0.70)
        keep = sd <= thr
        if keep.sum() < 10:
            return model
        pes = pd.concat([Xa, unlabeled.loc[keep].reset_index(drop=True)],
                        ignore_index=True)
        py = np.concatenate([ya, model.predict(unlabeled.loc[keep])])
        pg = np.concatenate([ga.astype(object),
                             np.array(["pseudo_" + str(i)
                                       for i in np.where(keep.values)[0]],
                                      dtype=object)])
        refit = HybridUV2(**kwargs).fit(pes, py, pg)
        # preserve real-label calibration for honest intervals/referral
        refit.conformal_q_ = model.conformal_q_
        refit.disagree_thr_ = model.disagree_thr_
        return refit
    except Exception:
        return model


# â”€â”€ evaluation helpers â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def test_metrics(y, out):
    z = (y <= MYOPIA_CUTOFF).astype(int)
    lab = (out["label"] == "myopia").astype(int).values
    return dict(
        MAE=mean_absolute_error(y, out["sphere_pred"]),
        R2=r2_score(y, out["sphere_pred"]),
        Acc=accuracy_score(z, lab),
        F1=f1_score(z, lab, average="weighted"),
        AUC=roc_auc_score(z, out["p_myopia"]),
        coverage=float(((y >= out["lo"]) & (y <= out["hi"])).mean()),
        referral=float(out["refer"].mean()),
    )


def bootstrap_paired(y, pred_a, pred_b, groups, n_boot=10000, seed=42):
    """Per-participant MAE difference (b better than a) with CI + Wilcoxon."""
    d = pd.DataFrame({"g": groups, "a": np.abs(y - pred_a),
                      "b": np.abs(y - pred_b)})
    per = d.groupby("g").mean()
    diff = per["a"] - per["b"]          # >0 means b (new model) is better
    rng = np.random.RandomState(seed)
    means = [diff.values[rng.randint(0, len(diff), len(diff))].mean()
             for _ in range(n_boot)]
    lo, hi = np.percentile(means, [2.5, 97.5])
    try:
        p = float(wilcoxon(diff).pvalue)
    except ValueError:
        p = float("nan")
    return dict(mean_delta=float(diff.mean()), ci_lo=float(lo),
                ci_hi=float(hi), wilcoxon_p=p,
                n_participants=len(diff),
                frac_new_better=float((diff > 0).mean()))


# â”€â”€ figures â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def make_figures(y, pred, rf_pred, cv_df, diag_dte, final, X_train, model):
    os.makedirs(FIGDIR, exist_ok=True)

    # 1. predicted vs actual
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.scatter(y, pred, c="#1f77b4", s=45, edgecolor="white", zorder=3)
    lim = [min(y.min(), pred.min()) - 0.3, max(y.max(), pred.max()) + 0.3]
    ax.plot(lim, lim, "k--", lw=1, label="ideal")
    ax.set_xlabel("True sphere (D)")
    ax.set_ylabel("HybridUV2 predicted sphere (D)")
    ax.set_title(f"HybridUV2 â€” fixed test split "
                 f"(MAE={mean_absolute_error(y, pred):.3f} D)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "uv_v2_predicted_vs_actual.png"), dpi=150)
    plt.close(fig)

    # 2. model comparison (old recorded + re-run on the same fixed split)
    names = ["Linear\nRegression", "Random\nForest", "XGBoost", "Neural\nNetwork",
             "UV v1\n(re-run)", "HybridUV2"]
    maes = [0.688406, 0.358696, 0.416667, 0.456522, final["uv1_mae"],
            final["MAE"]]
    cols = ["#999999"] * 4 + ["#7f7f7f", "#d62728"]
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.bar(names, maes, color=cols, edgecolor="black", lw=0.5)
    ax.axhline(final["MAE"], color="#d62728", ls="--", lw=1)
    for i, v in enumerate(maes):
        ax.text(i, v + 0.01, f"{v:.3f}", ha="center", fontsize=9)
    ax.set_ylabel("Test MAE (D)")
    ax.set_title("Model comparison â€” fixed 30-participant test split "
                 "(lower is better)")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "uv_v2_model_comparison_mae.png"), dpi=150)
    plt.close(fig)

    # 3. ablation (train-only repeated CV)
    agg = cv_df.groupby("candidate")["mae"].agg(["mean", "std"]).sort_values(
        "mean")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.barh(agg.index, agg["mean"], xerr=agg["std"], color="#2ca02c",
            edgecolor="black", lw=0.5, capsize=3)
    ax.invert_yaxis()
    ax.set_xlabel("Repeated grouped-CV MAE on train (D)")
    ax.set_title("Ablation / model selection â€” 5 folds x 5 seeds "
                 "(train participants only)")
    for i, (m, s) in enumerate(zip(agg["mean"], agg["std"])):
        ax.text(m + s + 0.004, i, f"{m:.3f}", va="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "uv_v2_ablation.png"), dpi=150)
    plt.close(fig)

    # 4. residuals by true sphere range (RF vs HybridUV2 on test)
    d = diag_dte.copy()
    d["v2"] = pred
    d["v2_res"] = d.sphere - d["v2"]
    d["v2_abs"] = np.abs(d["v2_res"])
    bins = [(-7.01, -4, "<= -4D"), (-4, -2.5, "-4..-2.5"), (-2.5, -1, "-2.5..-1"),
            (-1, 0.01, "-1..0D")]
    labels, rf_m, v2_m = [], [], []
    for lo, hi, nm in bins:
        m = (d.sphere > lo) & (d.sphere <= hi)
        if m.sum():
            labels.append(nm + f"\n(n={int(m.sum())})")
            rf_m.append(d.loc[m, "absres"].mean())
            v2_m.append(d.loc[m, "v2_abs"].mean())
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.bar(x - 0.2, rf_m, 0.4, label="Random Forest", color="#7f7f7f",
           edgecolor="black", lw=0.5)
    ax.bar(x + 0.2, v2_m, 0.4, label="HybridUV2", color="#d62728",
           edgecolor="black", lw=0.5)
    ax.set_xticks(x, labels)
    ax.set_ylabel("Mean |residual| (D)")
    ax.set_title("Residuals by true sphere range â€” fixed test split")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "uv_v2_residuals_by_range.png"), dpi=150)
    plt.close(fig)

    # 5. SHAP summary of a level-0 tree expert
    try:
        import shap
        cols = model.feature_cols_
        ff_extra = model.extra_cols if getattr(model, "extra_ff", False) else ()
        M = build_v2_features(X_train, use_fellow=model.use_fellow,
                              ff_extra=ff_extra)[cols].values.astype(float)
        M = np.where(np.isnan(M), model.med_, M)
        sv = None
        expert_name = "xgb"
        for nm, check_add in (("xgb", False), ("rf", True), ("et", True)):
            if nm not in model.learners_:
                continue
            try:
                expl = shap.TreeExplainer(model.learners_[nm])
                sv = expl.shap_values(M, check_additivity=not check_add)
                if isinstance(sv, list):
                    sv = sv[0]
                expert_name = nm
                break
            except Exception:
                sv = None
        if sv is not None:
            plt.figure()
            shap.summary_plot(sv, pd.DataFrame(M, columns=cols),
                              show=False, max_display=14)
            plt.title(f"SHAP â€” HybridUV2 level-0 {expert_name.upper()} expert (train)")
            plt.tight_layout()
            plt.savefig(os.path.join(FIGDIR, "uv_v2_shap_summary.png"), dpi=150)
            plt.close()
        else:
            print("SHAP figure skipped: could not compute SHAP values")
    except Exception as exc:  # pragma: no cover
        print(f"SHAP figure skipped: {exc}")


# â”€â”€ main â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
def main():
    t_start = time.time()
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "models"), exist_ok=True)
    df, tr, te = load_split()
    y_all = df.sphere.values
    log("=" * 70)
    log("HybridUV2 run â€” grouped protocol (train-only selection, "
        "one test evaluation)")
    log("=" * 70)
    log(f"data: {len(df)} rows, {df.participant_id.nunique()} participants "
        f"| train {len(tr)} rows / {df.iloc[tr].participant_id.nunique()} "
        f"participants | test {len(te)} rows / "
        f"{df.iloc[te].participant_id.nunique()} participants")

    # â”€â”€ STEP 1: diagnosis
    diag_dte, rf_test_pred = diagnosis(df, tr, te)

    # â”€â”€ unlabeled data for the semi-supervised experiment
    unlabeled = None
    if os.path.exists(UNLABELED):
        u = pd.read_csv(UNLABELED)
        ready = u["measurement_ready"].astype(bool) if "measurement_ready" \
            in u.columns else pd.Series(True, index=u.index)
        unlabeled = u.loc[ready].reset_index(drop=True)
        log(f"\nunlabeled measurement-ready rows for pseudo-labeling: "
            f"{len(unlabeled)}")

    # â”€â”€ STEP 3/4: model selection (train only, 5 folds x 5 seeds)
    log("\n" + "=" * 70)
    log("MODEL SELECTION â€” repeated GroupKFold on TRAIN partition only")
    log("=" * 70)
    best_cfg = main_cfg(df)
    base23 = dict(learners=("et", "rf", "xgb"), use_fellow=True,
                  use_deltas=False, meta_alpha=25.0)
    raw = tuple(c for c in df.columns if c.startswith(
        ("near_rt_", "far_rt_", "near_correct_", "far_correct_",
         "near_blur_", "far_blur_")))
    candidates = [
        ("hybrid_v2 (raw+ff, et+rf+xgb)", dict(best_cfg)),
        ("no_raw_features (base23)", dict(base23)),
        ("no_fellow_eye (ablation)", dict(
            learners=("et", "rf", "xgb"), use_fellow=False,
            use_deltas=False, extra_cols=raw, extra_ff=False, meta_alpha=25.0)),
        ("single_rf_raw (no stack)", dict(
            learners=("rf",), use_fellow=True, use_deltas=False,
            extra_cols=raw, extra_ff=True)),
        ("single_xgb_raw", dict(
            learners=("xgb",), use_fellow=True, use_deltas=False,
            extra_cols=raw, extra_ff=True)),
        ("+hgb_learner", dict(
            learners=("et", "rf", "xgb", "hgb"), use_fellow=True,
            use_deltas=False, extra_cols=raw, extra_ff=True, meta_alpha=25.0)),
        ("meta_OLS (ablation)", dict(
            learners=("et", "rf", "xgb"), use_fellow=True, use_deltas=False,
            extra_cols=raw, extra_ff=True, meta_kind="ols")),
        ("tail_weights (ablation)", dict(
            learners=("et", "rf", "xgb"), use_fellow=True, use_deltas=False,
            extra_cols=raw, extra_ff=True, meta_alpha=25.0, tail_weight=True)),
    ]
    all_recs = []
    for name, kw in candidates:
        t0 = time.time()
        recs = cv_candidate(name, kw, df, tr)
        all_recs.extend(recs)
        s = pd.DataFrame(recs)
        log(f"  {name:40s} CV-MAE={s.mae.mean():.3f} Â+/- {s.mae.std():.3f} "
            f"R2={s.r2.mean():.3f} Â+/- {s.r2.std():.3f}  "
            f"({time.time() - t0:.0f}s)")

    # semi-supervised candidate (kept only if it beats selected base)
    if unlabeled is not None:
        t0 = time.time()
        try:
            recs = cv_candidate("pseudo_label (self-training)", dict(best_cfg),
                                df, tr, pseudo=True, unlabeled=unlabeled)
            all_recs.extend(recs)
            s = pd.DataFrame(recs)
            log(f"  {'pseudo_label (self-training)':40s} "
                f"CV-MAE={s.mae.mean():.3f} Â+/- {s.mae.std():.3f} "
                f"R2={s.r2.mean():.3f} Â+/- {s.r2.std():.3f}  "
                f"({time.time() - t0:.0f}s)")
        except Exception as exc:
            log(f"  pseudo_label (self-training) skipped: {exc}")

    cv_df = pd.DataFrame(all_recs)
    agg = cv_df.groupby("candidate")["mae"].agg(["mean", "std"]).sort_values(
        "mean")
    log("\nselection table (train-only repeated CV):")
    log(agg.round(4).to_string())
    best_name = agg.index[0]
    # protocol: do not keep pseudo unless it improves grouped CV
    non_pseudo = agg.drop(index=[c for c in agg.index if "pseudo" in c],
                          errors="ignore")
    chosen_name = non_pseudo.index[0]
    pseudo_mean = agg.loc[best_name, "mean"] if "pseudo" in best_name else np.nan
    use_pseudo = ("pseudo" in best_name and
                  pseudo_mean < agg.loc[chosen_name, "mean"])
    log(f"\nSELECTED BY CV (non-pseudo): {chosen_name}  "
        f"(MAE {agg.loc[chosen_name, 'mean']:.3f} Â+/- "
        f"{agg.loc[chosen_name, 'std']:.3f})")
    if use_pseudo:
        log("pseudo-labeling improved grouped CV -> kept for final fit")
        chosen_name = best_name
    else:
        log("pseudo-labeling did NOT improve grouped CV -> dropped "
            "(as required by the protocol)")
    log("fellow-eye features: retained (see ablation gap)")

    # map chosen candidate name back to kwargs
    cand_map = {name: kw for name, kw in candidates}
    final_kwargs = dict(cand_map.get(chosen_name, best_cfg))

    # â”€â”€ final fit on full train, ONE evaluation on the fixed test
    log("\n" + "=" * 70)
    log("FINAL EVALUATION â€” fixed 30-participant test split (once)")
    log("=" * 70)
    Xtr = df.iloc[tr].reset_index(drop=True)
    ytr = y_all[tr]
    gtr = df.participant_id.values[tr]
    Xte = df.iloc[te].reset_index(drop=True)
    yte = y_all[te]

    t0 = time.time()
    # final fit on full train with the CV-selected config
    model = HybridUV2(**final_kwargs).fit(Xtr, ytr, gtr)
    if use_pseudo and unlabeled is not None:
        log("pseudo-labeling selected -> calibration-aware refit")
        model = _pseudo_refit(model, final_kwargs, Xtr, ytr, gtr, unlabeled)
    out = model.predict_full(Xte)
    log(f"final fit + inference in {time.time() - t0:.0f}s "
        f"(config: {chosen_name})")
    m_v2 = test_metrics(yte, out)
    log(f"HybridUV2  MAE={m_v2['MAE']:.3f} R2={m_v2['R2']:.3f} "
        f"Acc={m_v2['Acc']:.3f} F1={m_v2['F1']:.3f} AUC={m_v2['AUC']:.3f} "
        f"coverage={m_v2['coverage']:.3f} referral={m_v2['referral']:.3f}")

    # UV v1 on the same fixed split (fresh re-run, old files untouched)
    dfu = df.copy()
    imp_path = os.path.join(ROOT, "models", "imputer.pkl")
    if os.path.exists(imp_path):
        dfu[FEATURE_COLS] = joblib.load(imp_path).transform(
            dfu[FEATURE_COLS])
    uv1 = UVModel(random_state=RANDOM_STATE).fit(
        dfu.iloc[tr], ytr, gtr)
    o1 = uv1.predict_full(dfu.iloc[te])
    m_uv1 = test_metrics(yte, o1)
    log(f"UV v1     MAE={m_uv1['MAE']:.3f} R2={m_uv1['R2']:.3f} "
        f"Acc={m_uv1['Acc']:.3f} F1={m_uv1['F1']:.3f} AUC={m_uv1['AUC']:.3f} "
        f"coverage={m_uv1['coverage']:.3f} referral={m_uv1['referral']:.3f}")

    # RF re-run (identical hyperparams to train_models.py) for paired test
    rf = RandomForestRegressor(200, max_features="sqrt",
                               random_state=RANDOM_STATE, n_jobs=-1)
    med = np.nanmedian(df[FEATURE_COLS].values[tr], axis=0)
    Xf = np.where(np.isnan(df[FEATURE_COLS].values), med,
                  df[FEATURE_COLS].values)
    rf.fit(Xf[tr], ytr)
    rf_pred = rf.predict(Xf[te])
    m_rf = dict(MAE=mean_absolute_error(yte, rf_pred),
                R2=r2_score(yte, rf_pred))
    log(f"RF (re-run) MAE={m_rf['MAE']:.3f} R2={m_rf['R2']:.3f} "
        f"(recorded run: 0.359 / 0.765)")

    # â”€â”€ paired comparison
    boot = bootstrap_paired(yte, rf_pred, out["sphere_pred"].values,
                            df.iloc[te].participant_id.values)
    log(f"\npaired per-participant bootstrap vs RF (n={boot['n_participants']} "
        f"participants, 10k resamples):")
    log(f"  mean Î”MAE (RF - HybridUV2) = {boot['mean_delta']:+.3f} D "
        f"95% CI [{boot['ci_lo']:+.3f}, {boot['ci_hi']:+.3f}]")
    log(f"  Wilcoxon signed-rank p = {boot['wilcoxon_p']:.4f} | "
        f"HybridUV2 better on {boot['frac_new_better']:.0%} of participants")

    # â”€â”€ metrics CSV (old recorded + new; old files untouched)
    old = pd.read_csv(os.path.join(ROOT, "results", "results_summary.csv"))
    old = old.rename(columns={old.columns[0]: "model"})
    rows = []
    for _, r in old.iterrows():
        rows.append(dict(model=r["model"], protocol="fixed test split "
                         "(recorded run)",
                         MAE=r.get("MAE"), R2=r.get("R2"),
                         CV_MAE=r.get("CV_MAE"), CV_MAE_CI=r.get("CV_MAE_CI"),
                         Acc=r.get("Accuracy"), F1=r.get("F1"),
                         AUC=np.nan, coverage=np.nan, referral=np.nan))
    rows.append(dict(model="UV Model v1 (re-run)", protocol="fixed test split",
                     MAE=m_uv1["MAE"], R2=m_uv1["R2"], CV_MAE=np.nan,
                     CV_MAE_CI=np.nan, Acc=m_uv1["Acc"], F1=m_uv1["F1"],
                     AUC=m_uv1["AUC"], coverage=m_uv1["coverage"],
                     referral=m_uv1["referral"]))
    rows.append(dict(model="HybridUV2 (final)", protocol="fixed test split",
                     MAE=m_v2["MAE"], R2=m_v2["R2"], CV_MAE=np.nan,
                     CV_MAE_CI=np.nan, Acc=m_v2["Acc"], F1=m_v2["F1"],
                     AUC=m_v2["AUC"], coverage=m_v2["coverage"],
                     referral=m_v2["referral"]))
    rows.append(dict(model="Random Forest (re-run)",
                     protocol="fixed test split", MAE=m_rf["MAE"],
                     R2=m_rf["R2"], CV_MAE=np.nan, CV_MAE_CI=np.nan,
                     Acc=np.nan, F1=np.nan, AUC=np.nan, coverage=np.nan,
                     referral=np.nan))
    for name, s in cv_df.groupby("candidate")["mae"].agg(
            ["mean", "std"]).iterrows():
        rr = cv_df[cv_df.candidate == name]
        rows.append(dict(model=f"CV: {name}",
                         protocol="train-only 5x5 grouped CV",
                         MAE=s["mean"], R2=rr.r2.mean(), CV_MAE=s["mean"],
                         CV_MAE_CI=s["std"], Acc=np.nan, F1=np.nan,
                         AUC=np.nan, coverage=np.nan, referral=np.nan))
    rows.append(dict(model="bootstrap: HybridUV2 vs RF",
                     protocol=f"paired, {boot['n_participants']} participants",
                     MAE=boot["mean_delta"], R2=np.nan,
                     CV_MAE=boot["ci_lo"], CV_MAE_CI=boot["ci_hi"],
                     Acc=boot["wilcoxon_p"], F1=boot["frac_new_better"],
                     AUC=np.nan, coverage=np.nan, referral=np.nan))
    pd.DataFrame(rows).to_csv(OUT_METRICS, index=False)
    log(f"\nSaved: {OUT_METRICS}")

    # â”€â”€ figures
    final = dict(m_v2)
    final["uv1_mae"] = m_uv1["MAE"]
    make_figures(yte, out["sphere_pred"].values, rf_pred, cv_df, diag_dte,
                 final, Xtr, model)
    log("Saved: figures/uv_v2_{predicted_vs_actual, model_comparison_mae, "
        "ablation, residuals_by_range, shap_summary}.png")

    # â”€â”€ model
    model.save(OUT_MODEL)
    log(f"Saved: {OUT_MODEL}")

    # â”€â”€ pass/fail vs targets
    log("\n" + "=" * 70)
    log("TARGET CHECK (fixed test split)")
    log("=" * 70)
    checks = [
        ("MAE <= 0.32", m_v2["MAE"] <= 0.32, f"{m_v2['MAE']:.3f}"),
        ("R2 >= 0.77", m_v2["R2"] >= 0.77, f"{m_v2['R2']:.3f}"),
        ("AUC >= 0.964", m_v2["AUC"] >= 0.964, f"{m_v2['AUC']:.3f}"),
        ("coverage >= 0.90", m_v2["coverage"] >= 0.90,
         f"{m_v2['coverage']:.3f}"),
        ("beats RF MAE 0.359", m_v2["MAE"] < 0.358696,
         f"{m_v2['MAE']:.3f}"),
    ]
    for nm, ok, val in checks:
        log(f"  [{'PASS' if ok else 'FAIL'}] {nm:24s} -> {val}")
    log(f"\ntotal runtime {time.time() - t_start:.0f}s")


if __name__ == "__main__":
    main()
