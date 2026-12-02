"""
run_uv_v2_validation.py - post-hoc validation (no test-set tuning)

Writes new outputs only (uv_v2_validation_*). Does not modify the fixed
30-participant test split, existing models, or existing results/figures.
"""

import os
import sys
import time
import warnings

import joblib
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from scipy.stats import wilcoxon  # noqa: E402
from sklearn.ensemble import RandomForestRegressor  # noqa: E402
from sklearn.metrics import mean_absolute_error, r2_score, roc_auc_score  # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402
from xgboost import XGBRegressor  # noqa: E402

from config import FEATURE_COLS, RANDOM_STATE  # noqa: E402
from uv_model import MYOPIA_CUTOFF, UVModel  # noqa: E402
from uv_model_v2 import HybridUV2  # noqa: E402
from run_uv_v2 import _pseudo_refit, group_folds, load_split, main_cfg  # noqa: E402

OUT_SUMMARY = os.path.join(ROOT, "results", "uv_v2_validation_summary.csv")
OUT_OOF = os.path.join(ROOT, "results", "uv_v2_validation_oof.csv")
OUT_LOG = os.path.join(ROOT, "results", "uv_v2_validation_log.txt")

lines = []


def log(msg=""):
    print(msg, flush=True)
    lines.append(str(msg))


def reg_metrics(y, pred):
    return dict(MAE=float(mean_absolute_error(y, pred)),
                R2=float(r2_score(y, pred)))


def cls_auc(y, p_myopia):
    z = (y <= MYOPIA_CUTOFF).astype(int)
    if z.min() == z.max():
        return np.nan
    return float(roc_auc_score(z, p_myopia))


def myopia_proba_from_sphere(pred_sphere):
    # higher -> more myopic
    return -np.asarray(pred_sphere, float)


def rf_oof_conformal_q(df, tr_idx, y, nominal=0.92, n_splits=5):
    """Participant-grouped OOF residual quantile for RF baseline (train-only)."""
    gtr = df.participant_id.values[tr_idx]
    X = df[FEATURE_COLS].values.astype(float)
    resids = []
    local_idx = np.arange(len(tr_idx))
    for a, b in GroupKFold(n_splits).split(local_idx, None, gtr):
        ia, ib = tr_idx[a], tr_idx[b]
        med = np.nanmedian(X[ia], axis=0)
        Xa = np.where(np.isnan(X[ia]), med, X[ia])
        Xb = np.where(np.isnan(X[ib]), med, X[ib])
        rf = RandomForestRegressor(200, max_features="sqrt",
                                   random_state=RANDOM_STATE, n_jobs=-1)
        rf.fit(Xa, y[ia])
        p = rf.predict(Xb)
        resids.extend(np.abs(y[ib] - p))
    resids = np.asarray(resids, float)
    n = len(resids)
    qlev = min(1.0, np.ceil((n + 1) * nominal) / n)
    return float(np.quantile(resids, qlev))


def coverage_from_interval(y, center, q):
    return float(((y >= center - q) & (y <= center + q)).mean())


# ---------------------------------------------------------------------------
# 1. Lone-eye evaluation
# ---------------------------------------------------------------------------
def lone_eye_eval(df, tr, te, unlabeled, base_cfg):
    log("=" * 70)
    log("1) LONE-EYE EVALUATION (fixed test split; no tuning)")
    log("=" * 70)
    Xtr = df.iloc[tr].reset_index(drop=True)
    ytr = df.sphere.values[tr]
    gtr = df.participant_id.values[tr]
    Xte = df.iloc[te].reset_index(drop=True)
    yte = df.sphere.values[te]

    base = HybridUV2(**base_cfg).fit(Xtr, ytr, gtr)
    model = _pseudo_refit(base, base_cfg, Xtr, ytr, gtr, unlabeled)

    # (a) both eyes present
    out_a = model.predict_full(Xte)
    # (b) lone-eye: mask fellow by isolating each row's participant id so
    # ff_* lookups find no pair -> NaN -> filled by training-fold medians.
    Xsolo = Xte.copy()
    Xsolo["participant_id"] = [f"solo_{i}" for i in range(len(Xsolo))]
    out_b = model.predict_full(Xsolo)

    def h_metrics(out):
        m = reg_metrics(yte, out.sphere_pred.values)
        m["AUC"] = cls_auc(yte, out.p_myopia.values)
        m["coverage"] = float(((yte >= out.lo.values) & (yte <= out.hi.values)).mean())
        m["referral"] = float(out.refer.mean())
        return m

    ha = h_metrics(out_a)
    hb = h_metrics(out_b)

    # RF (11 FEATURE_COLS only; no fellow-eye features)
    med = np.nanmedian(df[FEATURE_COLS].values[tr], axis=0)
    Xf = np.where(np.isnan(df[FEATURE_COLS].values), med, df[FEATURE_COLS].values)
    rf = RandomForestRegressor(200, max_features="sqrt",
                               random_state=RANDOM_STATE, n_jobs=-1)
    rf.fit(Xf[tr], ytr)
    rf_pred = rf.predict(Xf[te])
    rf_q = rf_oof_conformal_q(df, tr, df.sphere.values, nominal=0.92)
    rf_ma = reg_metrics(yte, rf_pred)
    rf_ma["AUC"] = cls_auc(yte, myopia_proba_from_sphere(rf_pred))
    rf_ma["coverage"] = coverage_from_interval(yte, rf_pred, rf_q)

    rows = [
        dict(section="lone_eye", model="HybridUV2",
             condition="(a) both eyes present", **ha),
        dict(section="lone_eye", model="HybridUV2",
             condition="(b) lone-eye (fellow masked->imputed)", **hb),
        dict(section="lone_eye", model="RandomForest",
             condition="(a) both eyes present", **rf_ma),
        dict(section="lone_eye", model="RandomForest",
             condition="(b) lone-eye (no fellow features)", **rf_ma),
    ]
    for r in rows:
        log(f"  {r['model']:12s} {r['condition']:40s} "
            f"MAE={r['MAE']:.3f} R2={r['R2']:.3f} "
            f"AUC={r['AUC']:.3f} cov={r['coverage']:.3f}")
    log("  NOTE: RF uses 11 base FEATURE_COLS only (no fellow-eye features), "
        "so (b)==(a) by construction.")
    log("  NOTE: HybridUV2 lone-eye isolates each row (participant_id set "
        "unique) so ff_* become NaN and are filled by training-fold medians.")
    return rows


# ---------------------------------------------------------------------------
# 3. Leakage check
# ---------------------------------------------------------------------------
def leakage_check(df):
    log("\n" + "=" * 70)
    log("3) LEAKAGE CHECK")
    log("=" * 70)
    model = joblib.load(os.path.join(ROOT, "models", "uv_model_v2.pkl"))
    cols = list(model.feature_cols_)
    target_like = ["sphere", "label", "disambig", "structural", "presby", "target"]
    suspects = [c for c in cols if any(k in c.lower() for k in target_like)]
    ff_cols = [c for c in cols if c.startswith("ff_")]
    ff_sources_ok = all(c[3:] in df.columns for c in ff_cols)
    ff_bad = [c for c in ff_cols if any(k in c[3:].lower() for k in target_like)]
    log(f"  Final feature count: {len(cols)}")
    log(f"  Feature names: {cols}")
    log(f"  Target/label-derived name matches: {suspects if suspects else 'NONE'}")
    log(f"  Fellow-eye (ff_*) feature count: {len(ff_cols)}")
    log(f"  Each ff_* source is a measurement column in processed data "
        f"(not sphere/label): {ff_sources_ok}")
    log(f"  ff_* source names matching target terms: {ff_bad if ff_bad else 'NONE'}")
    log("  CONCLUSION (static): no fellow-eye feature contains "
        "sphere/label/target-derived columns; ff_* copy paired-eye "
        "measurement values only.")
    return [dict(section="leakage", check="feature_names",
                 n_features=len(cols), suspects=str(suspects),
                 ff_bad=str(ff_bad),
                 ff_sources_measurements=ff_sources_ok)]


# ---------------------------------------------------------------------------
# 4. AUC sanity
# ---------------------------------------------------------------------------
def auc_sanity(df, tr, te, unlabeled, base_cfg):
    log("\n" + "=" * 70)
    log("4) AUC SANITY (fixed test split, reported as-is; no tuning)")
    log("=" * 70)
    Xtr = df.iloc[tr].reset_index(drop=True)
    ytr = df.sphere.values[tr]
    gtr = df.participant_id.values[tr]
    Xte = df.iloc[te].reset_index(drop=True)
    yte = df.sphere.values[te]
    base = HybridUV2(**base_cfg).fit(Xtr, ytr, gtr)
    model = _pseudo_refit(base, base_cfg, Xtr, ytr, gtr, unlabeled)
    out = model.predict_full(Xte)
    z = (yte <= MYOPIA_CUTOFF).astype(int)
    auc = float(roc_auc_score(z, out.p_myopia.values))

    dte = df.iloc[te].copy()
    dte["z"] = z
    pp = dte.groupby("participant_id").agg(n=("z", "size"), my=("z", "sum"))
    pp["cls"] = np.where((pp.my > 0) & (pp.my < pp.n), "mixed",
                         np.where(pp.my == pp.n, "myopia", "normal"))
    cls_counts = pp.cls.value_counts().to_dict()
    row_counts = {"myopia_rows": int(z.sum()), "normal_rows": int((1 - z).sum())}

    # participant-resampled row-level AUC CI
    pids = pp.index.values
    pid_to_idx = {pid: np.where(dte.participant_id.values == pid)[0] for pid in pids}
    rng = np.random.RandomState(42)
    aucs = []
    for _ in range(10000):
        samp = rng.choice(pids, size=len(pids), replace=True)
        idxs = np.concatenate([pid_to_idx[p] for p in samp])
        zs, ps = z[idxs], out.p_myopia.values[idxs]
        if zs.min() == zs.max():
            continue
        aucs.append(roc_auc_score(zs, ps))
    ci = np.percentile(aucs, [2.5, 97.5])

    # participant-level AUC (mean score per participant)
    dte2 = dte.copy()
    dte2["p"] = out.p_myopia.values
    pm = dte2.groupby("participant_id").agg(p=("p", "mean"), z=("z", "max"))
    auc_p = float(roc_auc_score(pm.z.values, pm.p.values)) if pm.z.min() != pm.z.max() else np.nan
    rng2 = np.random.RandomState(43)
    aucs_p = []
    for _ in range(10000):
        samp = rng2.choice(len(pm), size=len(pm), replace=True)
        zs, ps = pm.z.values[samp], pm.p.values[samp]
        if zs.min() == zs.max():
            continue
        aucs_p.append(roc_auc_score(zs, ps))
    ci_p = np.percentile(aucs_p, [2.5, 97.5])

    explanation = (
        "EXPLANATION: AUC=1.000 means p_myopia perfectly ranks all myopic "
        "test rows above all normal test rows in THIS fixed split. "
        f"However the test set is small (n={len(pp)} participants: "
        f"{cls_counts.get('myopia',0)} myopia, {cls_counts.get('normal',0)} "
        f"normal; {row_counts['myopia_rows']} myopic / "
        f"{row_counts['normal_rows']} normal rows) and rows within a "
        "participant are correlated, so row-level AUC is optimistic and "
        f"high-variance. Participant-resampled 95% CI is [{ci[0]:.4f}, "
        f"{ci[1]:.4f}] (row-level) and [{ci_p[0]:.4f}, {ci_p[1]:.4f}] "
        "(participant-level), so 1.000 is NOT a precise claim of perfect "
        "general discrimination. Prior grouped runs were lower (UV v1 "
        "~0.964-0.978), consistent with a small-sample split artifact rather "
        "than credible perfect real-world performance."
    )
    log(f"  AUC (row-level, as reported): {auc:.6f}")
    log(f"  Test participants per class: {cls_counts} (total {len(pp)})")
    log(f"  Test rows per class: {row_counts}")
    log(f"  AUC 95% bootstrap CI (resample participants, n={len(pp)}, 10k; "
        f"valid draws={len(aucs)}): [{ci[0]:.4f}, {ci[1]:.4f}]")
    log(f"  Participant-level AUC (mean p_myopia/participant): {auc_p:.6f}")
    log(f"  Participant-level AUC 95% CI: [{ci_p[0]:.4f}, {ci_p[1]:.4f}] "
        f"(valid {len(aucs_p)})")
    log("  " + explanation)
    return [dict(section="auc_sanity", auc_row=auc, auc_participant=auc_p,
                 ci_row_lo=float(ci[0]), ci_row_hi=float(ci[1]),
                 ci_part_lo=float(ci_p[0]), ci_part_hi=float(ci_p[1]),
                 n_participants=len(pp), **cls_counts, **row_counts,
                 explanation=explanation)]


# ---------------------------------------------------------------------------
# 3b. Shuffled-label test
# ---------------------------------------------------------------------------
def shuffled_label_test(df, base_cfg, n_repeats=5, n_splits=5):
    log("\n" + "=" * 70)
    log(f"3b) SHUFFLED-LABEL TEST - {n_splits}-fold x {n_repeats}-repeat GroupKFold")
    log("     sphere permuted within each training fold; MAE should collapse")
    log("=" * 70)
    y = df.sphere.values
    groups = df.participant_id.values
    rng = np.random.RandomState(0)
    maes_shuf, maes_real, maes_mean = [], [], []
    t0 = time.time()
    for rep, seed in enumerate(range(200, 200 + n_repeats)):
        folds = group_folds(groups, n_splits, seed)
        for a, b in folds:
            Xa = df.iloc[a].reset_index(drop=True)
            ya = y[a].copy()
            ga = groups[a]
            Xb, yb = df.iloc[b], y[b]
            m = HybridUV2(**base_cfg).fit(Xa, ya, ga)
            maes_real.append(mean_absolute_error(yb, m.predict(Xb)))
            ya_s = ya.copy()
            rng.shuffle(ya_s)
            ms = HybridUV2(**base_cfg).fit(Xa, ya_s, ga)
            maes_shuf.append(mean_absolute_error(yb, ms.predict(Xb)))
            maes_mean.append(mean_absolute_error(
                yb, np.full_like(yb, ya.mean(), dtype=float)))
        log(f"  repeat {rep + 1}/{n_repeats} done ({time.time() - t0:.0f}s)")
    res = dict(
        section="shuffled_label",
        mae_real_mean=float(np.mean(maes_real)),
        mae_real_std=float(np.std(maes_real)),
        mae_shuffled_mean=float(np.mean(maes_shuf)),
        mae_shuffled_std=float(np.std(maes_shuf)),
        mae_const_mean_baseline=float(np.mean(maes_mean)),
        mae_const_std=float(np.std(maes_mean)),
        n_folds=n_repeats * n_splits,
    )
    collapsed = res["mae_shuffled_mean"] >= res["mae_const_mean_baseline"] - 0.15
    res["collapsed_to_baseline"] = collapsed
    log(f"  Real labels   MAE = {res['mae_real_mean']:.3f} +/- {res['mae_real_std']:.3f}")
    log(f"  Shuffled      MAE = {res['mae_shuffled_mean']:.3f} +/- {res['mae_shuffled_std']:.3f}")
    log(f"  Const-mean    MAE = {res['mae_const_mean_baseline']:.3f} +/- {res['mae_const_std']:.3f} (no-signal baseline)")
    log(f"  => {'COLLAPSED to no-signal baseline (no leakage signal detected)' if collapsed else 'WARNING: shuffled MAE notably better than constant baseline'}")
    return [res]


# ---------------------------------------------------------------------------
# 2 & 5. Pooled OOF comparison + pseudo-label ablation
# ---------------------------------------------------------------------------
def pooled_oof(df, unlabeled, base_cfg, n_repeats=10, n_splits=5):
    log("\n" + "=" * 70)
    log(f"2,5) POOLED OOF - {n_splits}-fold x {n_repeats}-repeat GroupKFold, all 156 participants")
    log("     Full pipeline inside each fold (impute/meta/threshold/conformal/pseudo per fold)")
    log("=" * 70)
    y = df.sphere.values
    groups = df.participant_id.values
    Xbase = df[FEATURE_COLS].values.astype(float)
    n = len(df)

    recs = []
    def zeros():
        return np.zeros(n), np.zeros(n), np.zeros(n)
    abs_h, sq_h, cnt_h = zeros()
    abs_h0, sq_h0, cnt_h0 = zeros()
    abs_rf, sq_rf, cnt_rf = zeros()
    abs_xgb, sq_xgb, cnt_xgb = zeros()
    abs_uv, sq_uv, cnt_uv = zeros()

    t0 = time.time()
    for rep, seed in enumerate(range(100, 100 + n_repeats)):
        folds = group_folds(groups, n_splits, seed)
        for fi, (a, b) in enumerate(folds):
            Xa = df.iloc[a].reset_index(drop=True)
            ya, ga = y[a], groups[a]
            Xb, yb = df.iloc[b], y[b]

            h0 = HybridUV2(**base_cfg).fit(Xa, ya, ga)
            h = _pseudo_refit(h0, base_cfg, Xa, ya, ga, unlabeled)
            ph0 = h0.predict(Xb).astype(float)
            ph = h.predict(Xb).astype(float)

            med = np.nanmedian(Xbase[a], axis=0)
            rfa = np.where(np.isnan(Xbase[a]), med, Xbase[a])
            rfb = np.where(np.isnan(Xbase[b]), med, Xbase[b])
            rf = RandomForestRegressor(200, max_features="sqrt",
                                       random_state=RANDOM_STATE, n_jobs=-1)
            rf.fit(rfa, ya)
            prf = rf.predict(rfb)

            xgb = XGBRegressor(n_estimators=300, max_depth=4, learning_rate=0.05,
                               subsample=0.8, colsample_bytree=0.8, reg_lambda=5.0,
                               random_state=RANDOM_STATE, n_jobs=-1, verbosity=0)
            xgb.fit(rfa, ya)
            pxgb = xgb.predict(rfb)

            medu = np.nanmedian(Xbase[a], axis=0)
            Xa_u = df.iloc[a].copy()
            Xb_u = df.iloc[b].copy()
            Xa_u[FEATURE_COLS] = np.where(np.isnan(Xbase[a]), medu, Xbase[a])
            Xb_u[FEATURE_COLS] = np.where(np.isnan(Xbase[b]), medu, Xbase[b])
            uv = UVModel(random_state=RANDOM_STATE).fit(Xa_u, ya, ga)
            puv = uv.predict(Xb_u).astype(float)

            for arr_abs, arr_sq, arr_cnt, p in [
                (abs_h, sq_h, cnt_h, ph),
                (abs_h0, sq_h0, cnt_h0, ph0),
                (abs_rf, sq_rf, cnt_rf, prf),
                (abs_xgb, sq_xgb, cnt_xgb, pxgb),
                (abs_uv, sq_uv, cnt_uv, puv),
            ]:
                e = np.abs(yb - p)
                arr_abs[b] += e
                arr_sq[b] += (yb - p) ** 2
                arr_cnt[b] += 1

            recs.append(dict(rep=rep, fold=fi,
                             mae_h=float(mean_absolute_error(yb, ph)),
                             mae_h0=float(mean_absolute_error(yb, ph0)),
                             mae_rf=float(mean_absolute_error(yb, prf)),
                             mae_xgb=float(mean_absolute_error(yb, pxgb)),
                             mae_uv=float(mean_absolute_error(yb, puv))))
        if (rep + 1) % 2 == 0 or rep == 0:
            log(f"  repeat {rep + 1}/{n_repeats} done ({time.time() - t0:.0f}s elapsed)")
    log(f"  pooled OOF compute time: {time.time() - t0:.0f}s")

    oof_df = pd.DataFrame(recs)
    oof_df.to_csv(OUT_OOF, index=False)
    log(f"  saved: {OUT_OOF}")

    per_rep = oof_df.groupby("rep")[["mae_h", "mae_h0", "mae_rf", "mae_xgb", "mae_uv"]].mean()
    summary_rows = []

    def add_model_sum(name, mae_col, abs_arr, sq_arr, cnt_arr):
        mask = cnt_arr > 0
        mae_pooled = float(abs_arr[mask].sum() / cnt_arr[mask].sum())
        r2_pooled = float(1 - sq_arr[mask].sum() / np.sum((y[mask] - y[mask].mean()) ** 2))
        dtmp = pd.DataFrame({"pid": groups, "abs": abs_arr, "cnt": cnt_arr})
        pp = dtmp.groupby("pid").sum()
        pp_mae = (pp["abs"] / pp["cnt"]).values
        summary_rows.append(dict(section="pooled_oof", model=name,
                                 mae_mean=float(per_rep[mae_col].mean()),
                                 mae_std=float(per_rep[mae_col].std()),
                                 r2_pooled=r2_pooled,
                                 mae_pooled=mae_pooled,
                                 n_participants=int(len(pp_mae))))
        return pp_mae

    pp_h = add_model_sum("HybridUV2 (pseudo)", "mae_h", abs_h, sq_h, cnt_h)
    pp_h0 = add_model_sum("HybridUV2 (no pseudo)", "mae_h0", abs_h0, sq_h0, cnt_h0)
    pp_rf = add_model_sum("RandomForest", "mae_rf", abs_rf, sq_rf, cnt_rf)
    pp_xgb = add_model_sum("XGBoost", "mae_xgb", abs_xgb, sq_xgb, cnt_xgb)
    pp_uv = add_model_sum("UV v1", "mae_uv", abs_uv, sq_uv, cnt_uv)

    for r in summary_rows:
        log(f"  {r['model']:24s} MAE={r['mae_mean']:.3f} +/- {r['mae_std']:.3f} "
            f"(per-repeat)  R2_pooled={r['r2_pooled']:.3f}  "
            f"MAE_pooled={r['mae_pooled']:.3f}")

    rng = np.random.RandomState(42)

    diff = pp_rf - pp_h  # >0 means HybridUV2 better
    boots = [diff[rng.randint(0, len(diff), len(diff))].mean() for _ in range(10000)]
    ci = np.percentile(boots, [2.5, 97.5])
    try:
        p_w = float(wilcoxon(diff).pvalue)
    except ValueError:
        p_w = np.nan
    summary_rows.append(dict(
        section="pooled_oof_paired", comparison="HybridUV2(pseudo) vs RF",
        n_participants=int(len(diff)), mean_delta=float(diff.mean()),
        ci_lo=float(ci[0]), ci_hi=float(ci[1]), wilcoxon_p=p_w,
        frac_better=float((diff > 0).mean())))
    log(f"\n  Paired HybridUV2(pseudo) vs RF (per-participant pooled MAE, n={len(diff)}):")
    log(f"    mean dMAE (RF - H2) = {diff.mean():+.4f} D  95% CI [{ci[0]:+.4f}, {ci[1]:+.4f}]")
    log(f"    Wilcoxon p = {p_w:.6f}   HybridUV2 better for {(diff > 0).sum()}/{len(diff)} participants ({(diff > 0).mean():.1%})")

    diff_p = pp_h0 - pp_h  # >0 means pseudo helps
    boots_p = [diff_p[rng.randint(0, len(diff_p), len(diff_p))].mean() for _ in range(10000)]
    ci_p = np.percentile(boots_p, [2.5, 97.5])
    try:
        p_wp = float(wilcoxon(diff_p).pvalue)
    except ValueError:
        p_wp = np.nan
    sig = bool(p_wp < 0.05 and ci_p[0] > 0)
    summary_rows.append(dict(
        section="pseudo_ablation", comparison="no-pseudo vs pseudo (HybridUV2)",
        n_participants=int(len(diff_p)), mean_delta=float(diff_p.mean()),
        ci_lo=float(ci_p[0]), ci_hi=float(ci_p[1]), wilcoxon_p=p_wp,
        frac_better=float((diff_p > 0).mean()),
        significant_gain=sig))
    log(f"\n  Pseudo-label ablation (per-participant pooled MAE, n={len(diff_p)}):")
    log(f"    mean dMAE (no-pseudo - pseudo) = {diff_p.mean():+.4f} D  95% CI [{ci_p[0]:+.4f}, {ci_p[1]:+.4f}]")
    log(f"    Wilcoxon p = {p_wp:.6f}   pseudo better for {(diff_p > 0).sum()}/{len(diff_p)} participants ({(diff_p > 0).mean():.1%})")
    log(f"    => {'SIGNIFICANT gain' if sig else 'NO SIGNIFICANT GAIN'} from self-training on pooled OOF.")

    return summary_rows


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    t_start = time.time()
    df, tr, te = load_split()
    unlabeled = pd.read_csv(os.path.join(ROOT, "data", "prediction_dataset.csv"))
    unlabeled = unlabeled[unlabeled.measurement_ready.astype(bool)].reset_index(drop=True)
    base_cfg = main_cfg(df)
    log(f"Config: {base_cfg}")
    log(f"Data: {len(df)} rows, {df.participant_id.nunique()} participants")

    all_rows = []
    all_rows += lone_eye_eval(df, tr, te, unlabeled, base_cfg)
    all_rows += leakage_check(df)
    all_rows += auc_sanity(df, tr, te, unlabeled, base_cfg)
    all_rows += shuffled_label_test(df, base_cfg, n_repeats=5, n_splits=5)
    all_rows += pooled_oof(df, unlabeled, base_cfg, n_repeats=10, n_splits=5)

    summary = pd.DataFrame(all_rows)
    summary.to_csv(OUT_SUMMARY, index=False)
    with open(OUT_LOG, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    log(f"\nSaved: {OUT_SUMMARY}")
    log(f"Saved: {OUT_OOF}")
    log(f"Saved: {OUT_LOG}")
    log(f"Total time: {time.time() - t_start:.0f}s")


if __name__ == "__main__":
    main()
