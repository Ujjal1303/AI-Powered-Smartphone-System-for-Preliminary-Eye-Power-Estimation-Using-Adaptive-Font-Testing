import os, sys, warnings
warnings.filterwarnings("ignore")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import (
    mean_absolute_error, r2_score, accuracy_score, f1_score,
    confusion_matrix, ConfusionMatrixDisplay, roc_curve, auc,
    precision_recall_curve, average_precision_score, roc_auc_score
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
os.chdir(ROOT)
os.makedirs("figures", exist_ok=True)
os.makedirs("results", exist_ok=True)

def savefig(path, **kwargs):
    last = None
    for i in range(5):
        try:
            plt.tight_layout()
            plt.savefig(path, dpi=300, bbox_inches="tight", **kwargs)
            plt.close()
            return
        except Exception as e:
            last = e
            import time; time.sleep(0.4*(i+1))
    plt.close()
    print(f"WARN: could not save {path}: {last}")

def snap025(y):
    return np.round(np.asarray(y, float) * 4) / 4

# ---- Load data ----
splits = joblib.load("data/preprocessed_splits.pkl")
X_train = splits["X_train"]; X_test = splits["X_test"]
X_train_s = splits["X_train_scaled"]; X_test_s = splits["X_test_scaled"]
y_reg_test = np.asarray(splits["y_reg_test"], float)
y_cls_test = np.asarray(splits["y_cls_test"], int)
y_cls_train = np.asarray(splits["y_cls_train"], int)
try:
    import config as _cfg
    default_feats = _cfg.FEATURE_COLS
except Exception:
    default_feats = [f"f{i}" for i in range(X_test.shape[1])]
feat_cols = splits.get("feature_cols") or default_feats
classes = list(splits.get("label_encoder_classes", ["myopia","normal"]))
X_test_df = pd.DataFrame(X_test, columns=feat_cols)
myopia_cut = -0.50

# ---- Helpers ----
rows = []  # consolidated metrics
def add_row(model, protocol, **kw):
    d = {"Model": model, "Protocol": protocol}
    d.update(kw); rows.append(d)

def reg_metrics(y, p):
    return {"MAE_D": mean_absolute_error(y,p), "R2": r2_score(y,p)}

def cls_metrics(y_true, y_pred, y_score=None):
    out = {"Accuracy": accuracy_score(y_true,y_pred),
           "F1_macro": f1_score(y_true,y_pred, average="macro"),
           "F1_weighted": f1_score(y_true,y_pred, average="weighted")}
    if y_score is not None:
        try:
            if y_score.ndim==2: score = y_score[:,1]
            else: score = y_score
            if len(np.unique(y_true))==2:
                out["AUC"] = roc_auc_score(y_true, score)
        except Exception:
            pass
    return out

# ---- Collect predictions ----
preds = {}  # name -> dict(y_pred, y_proba, kind)

# Linear Regression
try:
    lr = joblib.load("models/linear_regression.pkl")
    p = snap025(lr.predict(X_test_s))
    preds["Linear Regression"] = {"reg": p}
    add_row("Linear Regression", "fixed test split", **reg_metrics(y_reg_test,p))
except Exception as e:
    print("LR err", e)

# Random Forest reg/cls
try:
    rf = joblib.load("models/random_forest_regressor.pkl")
    p = snap025(rf.predict(X_test_s))
    preds["Random Forest"] = {"reg": p}
    m = reg_metrics(y_reg_test,p)
except Exception as e:
    print("RF reg err", e); m={}
try:
    rfc = joblib.load("models/random_forest_classifier.pkl")
    pc = rfc.predict(X_test_s)
    pp = rfc.predict_proba(X_test_s) if hasattr(rfc,"predict_proba") else None
    preds.setdefault("Random Forest",{})["cls"]=pc; preds["Random Forest"]["proba"]=pp
    cm = cls_metrics(y_cls_test, pc, pp)
    m.update(cm)
    fig, ax = plt.subplots(figsize=(5,4))
    ConfusionMatrixDisplay(confusion_matrix(y_cls_test,pc), display_labels=classes).plot(ax=ax, cmap="Blues", colorbar=False)
    ax.set_title("Confusion Matrix - Random Forest")
    savefig("figures/confusion_matrix_rf.png")
except Exception as e:
    print("RF cls err", e)
if m: add_row("Random Forest", "fixed test split", **m)

# XGBoost reg/cls
try:
    xgr = joblib.load("models/xgboost_regressor.pkl")
    p = snap025(xgr.predict(X_test_s))
    preds["XGBoost"] = {"reg": p}
    m = reg_metrics(y_reg_test,p)
except Exception as e:
    print("XGB reg err", e); m={}
try:
    xgc = joblib.load("models/xgboost_classifier.pkl")
    pc = xgc.predict(X_test_s)
    pp = xgc.predict_proba(X_test_s) if hasattr(xgc,"predict_proba") else None
    preds.setdefault("XGBoost",{})["cls"]=pc; preds["XGBoost"]["proba"]=pp
    cm = cls_metrics(y_cls_test, pc, pp)
    m.update(cm)
    fig, ax = plt.subplots(figsize=(5,4))
    ConfusionMatrixDisplay(confusion_matrix(y_cls_test,pc), display_labels=classes).plot(ax=ax, cmap="Greens", colorbar=False)
    ax.set_title("Confusion Matrix - XGBoost")
    savefig("figures/confusion_matrix_xgboost.png")
except Exception as e:
    print("XGB cls err", e)
if m: add_row("XGBoost", "fixed test split", **m)

# Neural Network
try:
    import tensorflow as tf
    nn = tf.keras.models.load_model("models/nn_hyperopia.keras")
    p = snap025(nn.predict(X_test_s, verbose=0).reshape(-1))
    preds["Neural Network"] = {"reg": p}
    add_row("Neural Network", "fixed test split", **reg_metrics(y_reg_test,p))
except Exception as e:
    print("NN err", e)

# Best XGB calibrated
try:
    meta = joblib.load("models/best_xgb_meta.pkl")
    bx = joblib.load("models/best_xgb_calibrated.pkl")
    idx = meta.get("feature_idx", list(range(X_test_s.shape[1])))
    Xb = X_test_s[:, idx]
    pproba = bx.predict_proba(Xb)
    bcls_model = getattr(bx, "classes_", np.array([0,1]))
    thr = meta.get("threshold", 0.5)
    pos_idx = int(np.where(bcls_model==1)[0][0]) if 1 in bcls_model else 1
    p1 = pproba[:, pos_idx]
    pc = (p1 >= thr).astype(int)
    preds["Best XGB (calibrated)"] = {"cls": pc, "proba": pproba}
    m = cls_metrics(y_cls_test, pc, pproba)
    try:
        m["AUC_normal"] = roc_auc_score(y_cls_test, p1)
        m["AUC_myopia"] = roc_auc_score(1-y_cls_test, 1-p1)
    except Exception: pass
    add_row("Best XGB (calibrated)", "fixed test split (9 feat, isotonic)", **m)
    fig, ax = plt.subplots(figsize=(5,4))
    ConfusionMatrixDisplay(confusion_matrix(y_cls_test,pc), display_labels=classes).plot(ax=ax, cmap="Purples", colorbar=False)
    ax.set_title("Confusion Matrix - Best XGB (calibrated)")
    savefig("figures/confusion_matrix_best_xgb_calibrated.png")
except Exception as e:
    print("Best XGB err", e)

# UV v1 - FRESH fit on train only (the shipped uv_model.pkl was fit on all
# rows including test -> inference from that pickle would leak; retrain here)
try:
    import time as _time
    from uv_model import UVModel, MYOPIA_CUTOFF
    from run_uv_v2 import load_split as _load_split
    _df, _tr, _te = _load_split()
    _y_all = _df["sphere"].values
    _g_all = _df["participant_id"].values
    _dfu = _df.copy()
    _imp_path = "models/imputer.pkl"
    if os.path.exists(_imp_path):
        from config import FEATURE_COLS as _FC
        _dfu[_FC] = joblib.load(_imp_path).transform(_dfu[_FC])
    _t0 = _time.time()
    uv1 = UVModel(random_state=42).fit(
        _dfu.iloc[_tr], _y_all[_tr], _g_all[_tr])
    out = uv1.predict_full(_dfu.iloc[_te].reset_index(drop=True))
    print(f"UV1 fresh train-only fit: {_time.time()-_t0:.1f}s")
    yte = _y_all[_te]
    if "sphere_pred" in out.columns:
        p = snap025(out["sphere_pred"].values)
        preds["UV Model v1"] = {"reg": p, "uv_out": out}
        m = reg_metrics(yte, p)
        if "p_myopia" in out.columns:
            pm = out["p_myopia"].values
            z = (yte <= MYOPIA_CUTOFF).astype(int)
            lab = (out["label"] == "myopia").astype(int).values
            m.update(cls_metrics(1-z, 1-lab, np.column_stack([pm, 1-pm])))
            try: m["AUC_myopia"] = roc_auc_score(z, pm)
            except Exception: pass
            # encode as y_cls_test convention (0=myopia,1=normal)
            pc_cls = 1 - lab
            preds["UV Model v1"]["cls"] = pc_cls
            preds["UV Model v1"]["proba"] = np.column_stack([pm, 1-pm])
            fig, ax = plt.subplots(figsize=(5,4))
            ConfusionMatrixDisplay(confusion_matrix(z, lab), display_labels=["myopia","normal"]).plot(ax=ax, cmap="Oranges", colorbar=False)
            ax.set_title("Confusion Matrix - UV Model v1 (fresh train-only fit)")
            savefig("figures/confusion_matrix_uv_v1.png")
        if "lo" in out.columns and "hi" in out.columns:
            m["Coverage90"] = float(((yte >= out["lo"].values) & (yte <= out["hi"].values)).mean())
        if "refer" in out.columns:
            m["ReferralRate"] = float(out["refer"].mean())
        add_row("UV Model v1", "fixed test split (fresh train-only fit)", **m)
except Exception as e:
    import traceback; traceback.print_exc()
    print("UV1 err", e)

# HybridUV2 - FRESH fit on train only (same protocol as run_uv_v2.py)
try:
    import time as _time
    from uv_model_v2 import HybridUV2
    from uv_model import MYOPIA_CUTOFF as _CUT
    from run_uv_v2 import load_split as _ls2, main_cfg as _mcfg, _pseudo_refit
    _df2, _tr2, _te2 = _ls2()
    _y2 = _df2["sphere"].values
    _g2 = _df2["participant_id"].values
    _cfg2 = _mcfg(_df2)
    _Xtr2 = _df2.iloc[_tr2].reset_index(drop=True)
    _t0 = _time.time()
    _base2 = HybridUV2(**_cfg2).fit(_Xtr2, _y2[_tr2], _g2[_tr2])
    _unlab = None
    if os.path.exists("data/prediction_dataset.csv"):
        _u = pd.read_csv("data/prediction_dataset.csv")
        _ready = _u["measurement_ready"].astype(bool) if "measurement_ready" in _u.columns else pd.Series(True, index=_u.index)
        _unlab = _u.loc[_ready].reset_index(drop=True)
    uv2 = _pseudo_refit(_base2, _cfg2, _Xtr2, _y2[_tr2], _g2[_tr2], _unlab)
    out = uv2.predict_full(_df2.iloc[_te2].reset_index(drop=True))
    print(f"HybridUV2 fresh train-only fit (+pseudo): {_time.time()-_t0:.1f}s")
    yte = _y2[_te2]
    if "sphere_pred" in out.columns:
        p = snap025(out["sphere_pred"].values)
        preds["HybridUV2"] = {"reg": p, "uv_out": out}
        m = reg_metrics(yte, p)
        if "p_myopia" in out.columns:
            pm = out["p_myopia"].values
            z = (yte <= _CUT).astype(int)
            lab = (out["label"] == "myopia").astype(int).values
            m.update(cls_metrics(1-z, 1-lab, np.column_stack([pm, 1-pm])))
            try: m["AUC_myopia"] = roc_auc_score(z, pm)
            except Exception: pass
            pc_cls = 1 - lab
            preds["HybridUV2"]["cls"] = pc_cls
            preds["HybridUV2"]["proba"] = np.column_stack([pm, 1-pm])
            fig, ax = plt.subplots(figsize=(5,4))
            ConfusionMatrixDisplay(confusion_matrix(z, lab), display_labels=["myopia","normal"]).plot(ax=ax, cmap="RdPu", colorbar=False)
            ax.set_title("Confusion Matrix - HybridUV2 (fresh train-only fit)")
            savefig("figures/confusion_matrix_hybrid_uv2.png")
        if "lo" in out.columns and "hi" in out.columns:
            m["Coverage90"] = float(((yte >= out["lo"].values) & (yte <= out["hi"].values)).mean())
        if "refer" in out.columns:
            m["ReferralRate"] = float(out["refer"].mean())
        add_row("HybridUV2", "fixed test split (fresh train-only fit, pseudo)", **m)
except Exception as e:
    import traceback; traceback.print_exc()
    print("UV2 err", e)

# ---- Merge in existing summary files (grouped/CV protocols) ----
def merge_csv(path, source_note=None):
    if not os.path.exists(path): return None
    try:
        df = pd.read_csv(path)
        df["_source"] = source_note or os.path.basename(path)
        return df
    except Exception as e:
        print('merge err', path, e); return None

uvr = merge_csv("results/uv_model_results.csv", "uv_model_results")
if uvr is not None and {"model","MAE"}.issubset(uvr.columns):
    g = uvr.groupby("model").agg({"MAE":"mean","R2":"mean","Acc":"mean","F1":"mean","AUC":"mean"}).reset_index()
    for _,r in g.iterrows():
        add_row(r["model"], "UV v1 grouped held-out (5 repeats mean)", MAE_D=r["MAE"], R2=r["R2"], Accuracy=r["Acc"], F1_weighted=r["F1"], AUC=r["AUC"])

v2m = merge_csv("results/uv_v2_metrics.csv", "uv_v2_metrics")
if v2m is not None:
    for _,r in v2m.iterrows():
        model = r.get("model", "?"); proto = r.get("protocol","")
        d = {k:r[k] for k in ["MAE","R2","Acc","F1","AUC","coverage","referral"] if k in r.index and pd.notna(r[k])}
        dd={}
        if "MAE" in d: dd["MAE_D"]=d["MAE"]
        if "R2" in d: dd["R2"]=d["R2"]
        if "Acc" in d: dd["Accuracy"]=d["Acc"]
        if "F1" in d: dd["F1_weighted"]=d["F1"]
        if "AUC" in d: dd["AUC"]=d["AUC"]
        if "coverage" in d: dd["Coverage90"]=d["coverage"]
        if "referral" in d: dd["ReferralRate"]=d["referral"]
        add_row(model, proto or "uv_v2_metrics", **dd)

v2v = merge_csv("results/uv_v2_validation_summary.csv", "uv_v2_validation_summary")
if v2v is not None and "section" in v2v.columns:
    pooled = v2v[v2v["section"].astype(str).str.contains("pooled_oof$", na=False, regex=True)]
    for _,r in pooled.iterrows():
        model = r.get("model","?")
        dd={}
        for src,dst in [("mae_mean","MAE_D"),("mae_pooled","MAE_pooled"),("r2_pooled","R2"),("r2_mean","R2_mean")]:
            if src in r.index and pd.notna(r[src]): dd[dst]=r[src]
        add_row(model, "pooled OOF 5x5 grouped CV (validation)", **dd)

# ---- Consolidated table ----
res_df = pd.DataFrame(rows)
col_order = ["Model","Protocol","MAE_D","R2","CV_MAE","Accuracy","F1_macro","F1_weighted","AUC","AUC_myopia","AUC_normal","Coverage90","ReferralRate"]
for c in col_order:
    if c not in res_df.columns: res_df[c]=np.nan
extras=[c for c in res_df.columns if c not in col_order]
res_df = res_df[col_order+extras]
disp = res_df.copy()
for c in disp.columns:
    if disp[c].dtype.kind in 'fc':
        disp[c]=disp[c].map(lambda x: round(x,4) if pd.notna(x) else np.nan)
disp.to_csv("results/consolidated_model_results.csv", index=False)

def good_marks(row):
    marks=[]
    for k in ["Accuracy","F1_macro","F1_weighted","AUC","AUC_myopia","AUC_normal","Coverage90","R2"]:
        v=row.get(k)
        if pd.notna(v) and v>=0.90: marks.append(f"{k}={v:.3f}")
    return "; ".join(marks)
disp["Good_>=90%"] = disp.apply(good_marks, axis=1)

md_lines = []
md_lines.append("# Model Results (consolidated)\n")
try:
    md_lines.append(disp.to_markdown(index=False))
except Exception:
    md_lines.append(disp.to_csv(index=False))
md_lines.append("\n## >90% metrics (good)\n")
good = disp[disp["Good_>=90%"]!=""][ ["Model","Protocol","Good_>=90%"] ]
try:
    md_lines.append(good.to_markdown(index=False) if len(good) else "None")
except Exception:
    md_lines.append(good.to_csv(index=False) if len(good) else "None")
with open("results/model_results_table.md","w",encoding="utf-8") as f:
    f.write("\n".join(md_lines))
print("\n--- CONSOLIDATED TABLE ---")
try:
    print(disp.to_string(index=False))
except Exception:
    print(disp)
print("\n--- GOOD >=90% ---")
print(good.to_string(index=False) if len(good) else "None")
print("\nSaved results/model_results_table.md and results/consolidated_model_results.csv")

# ---- Figures: model comparison bars ----
fixed = disp[disp["Protocol"].astype(str).str.contains("fixed test", na=False)].copy()
regfix = fixed[pd.notna(fixed["MAE_D"])].drop_duplicates(subset=["Model"], keep="first")
if len(regfix):
    fig, ax = plt.subplots(figsize=(8,4))
    colors = ["#2ecc71" if v<0.35 else "#3498db" for v in regfix["MAE_D"]]
    ax.bar(regfix["Model"], regfix["MAE_D"], color=colors)
    ax.set_ylabel("MAE (D)"); ax.set_title("Sphere Regression MAE - fixed test split")
    ax.tick_params(axis='x', rotation=25)
    for i,v in enumerate(regfix["MAE_D"]): ax.text(i,v, f"{v:.3f}", ha='center', va='bottom', fontsize=8)
    savefig("figures/all_models_mae_comparison.png")
    fig, ax = plt.subplots(figsize=(8,4))
    colors = ["#2ecc71" if (pd.notna(v) and v>=0.9) else "#9b59b6" for v in regfix["R2"]]
    ax.bar(regfix["Model"], regfix["R2"], color=colors)
    ax.axhline(0.9, color='red', ls='--', lw=1, label='0.90')
    ax.set_ylabel("RÂ²"); ax.set_title("Sphere Regression RÂ² - fixed test split"); ax.legend()
    ax.tick_params(axis='x', rotation=25)
    for i,v in enumerate(regfix["R2"]): 
        if pd.notna(v): ax.text(i,v, f"{v:.3f}", ha='center', va='bottom', fontsize=8)
    savefig("figures/all_models_r2_comparison.png")

clsfix = fixed[pd.notna(fixed["Accuracy"]) | pd.notna(fixed["AUC"])].drop_duplicates(subset=["Model"], keep="first")
if len(clsfix):
    fig, ax = plt.subplots(figsize=(9,4))
    x = np.arange(len(clsfix)); w=0.25
    for j,(col,label,color) in enumerate([("Accuracy","Accuracy","#27ae60"),("F1_weighted","F1 (w)","#2980b9"),("AUC","AUC","#8e44ad")]):
        vals = clsfix[col].fillna(0).values
        ax.bar(x+(j-1)*w, vals, w, label=label, color=color)
    ax.axhline(0.9, color='red', ls='--', lw=1, label='0.90 threshold')
    ax.set_xticks(x); ax.set_xticklabels(clsfix["Model"], rotation=20, ha='right')
    ax.set_ylim(0,1.05); ax.set_ylabel("Score"); ax.set_title("Classification metrics - fixed test split")
    ax.legend(fontsize=8)
    savefig("figures/all_models_classification_comparison.png")

# ---- Predicted vs Actual + residuals + histograms per regressor ----
for name, info in preds.items():
    if "reg" not in info: continue
    yp = np.asarray(info["reg"], float)
    resid = yp - y_reg_test
    fig, ax = plt.subplots(figsize=(5,5))
    ax.scatter(y_reg_test, yp, alpha=0.7)
    mn,mx = min(y_reg_test.min(), yp.min())-0.5, max(y_reg_test.max(), yp.max())+0.5
    ax.plot([mn,mx],[mn,mx],'r--',lw=1)
    ax.set_xlabel("Actual sphere (D)"); ax.set_ylabel("Predicted sphere (D)")
    ax.set_title(f"Predicted vs Actual - {name}\nMAE={mean_absolute_error(y_reg_test,yp):.3f}D, RÂ²={r2_score(y_reg_test,yp):.3f}")
    safe = name.lower().replace(' ','_').replace('(','').replace(')','')
    savefig(f"figures/pred_vs_actual_{safe}.png")
    fig, ax = plt.subplots(figsize=(6,4))
    ax.scatter(yp, resid, alpha=0.7)
    ax.axhline(0,color='r',ls='--')
    ax.set_xlabel("Predicted (D)"); ax.set_ylabel("Residual (Pred-Actual, D)")
    ax.set_title(f"Residuals - {name}")
    savefig(f"figures/residuals_{safe}.png")
    fig, ax = plt.subplots(figsize=(6,4))
    ax.hist(resid, bins=15, color="#3498db", edgecolor='white', alpha=0.85)
    ax.axvline(0,color='r',ls='--')
    ax.set_xlabel("Residual (D)"); ax.set_ylabel("Count"); ax.set_title(f"Residual histogram - {name}")
    savefig(f"figures/residual_hist_{safe}.png")
    fig, ax = plt.subplots(figsize=(6,4))
    ax.hist(np.abs(resid), bins=15, color="#e67e22", edgecolor='white', alpha=0.85)
    ax.set_xlabel("Absolute error (D)"); ax.set_ylabel("Count"); ax.set_title(f"Absolute error histogram - {name}")
    savefig(f"figures/abs_error_hist_{safe}.png")

# ---- ROC and PR curves ----
fig_roc, ax_roc = plt.subplots(figsize=(6,5))
fig_pr, ax_pr = plt.subplots(figsize=(6,5))
has_roc=False
for name, info in preds.items():
    if "proba" not in info or info.get("proba") is None: continue
    pp = info["proba"]
    if pp.ndim==2 and pp.shape[1]==2:
        score = pp[:,1]
        fpr,tpr,_ = roc_curve(y_cls_test, score)
        ax_roc.plot(fpr,tpr,label=f"{name} (AUC={auc(fpr,tpr):.3f})")
        prec,rec,_ = precision_recall_curve(y_cls_test, score)
        ap = average_precision_score(y_cls_test, score)
        ax_pr.plot(rec,prec,label=f"{name} (AP={ap:.3f})")
        has_roc=True
if has_roc:
    ax_roc.plot([0,1],[0,1],'k--',lw=1); ax_roc.set_xlabel('FPR'); ax_roc.set_ylabel('TPR (positive=normal)'); ax_roc.set_title('ROC curves'); ax_roc.legend(fontsize=8)
    savefig("figures/roc_curves.png")
    ax_pr.set_xlabel('Recall'); ax_pr.set_ylabel('Precision'); ax_pr.set_title('Precision-Recall curves (positive=normal)'); ax_pr.legend(fontsize=8)
    savefig("figures/pr_curves.png")
else:
    plt.close(fig_roc); plt.close(fig_pr)

# ---- Pie charts ----
fig, ax = plt.subplots(figsize=(5,5))
vals = pd.Series(y_cls_test).value_counts().sort_index()
labels_p = [classes[i] if i < len(classes) else str(i) for i in vals.index]
ax.pie(vals.values, labels=labels_p, autopct='%1.1f%%', startangle=90, colors=["#e74c3c","#2ecc71","#3498db"][:len(vals)])
ax.set_title("Test set class distribution (eyes)")
savefig("figures/pie_class_distribution.png")

for name, info in preds.items():
    if "cls" not in info: continue
    pc = np.asarray(info["cls"])
    correct = (pc==y_cls_test).sum(); incorrect = len(y_cls_test)-correct
    acc = correct/len(y_cls_test)
    fig, ax = plt.subplots(figsize=(4.5,4.5))
    cols = ["#2ecc71","#e74c3c"] if acc>=0.9 else ["#3498db","#e67e22"]
    ax.pie([correct,incorrect], labels=[f"Correct ({correct})", f"Incorrect ({incorrect})"], autopct='%1.1f%%', colors=cols, startangle=90)
    ax.set_title(f"Prediction outcome - {name}\nAccuracy={acc*100:.1f}% {'(>=90% good)' if acc>=0.9 else ''}")
    safe=name.lower().replace(' ','_').replace('(','').replace(')','')
    savefig(f"figures/pie_correct_{safe}.png")

good_models = disp[disp["Good_>=90%"]!=""]
if len(good_models):
    counts = good_models["Model"].value_counts()
    fig, ax = plt.subplots(figsize=(6,5))
    ax.pie(counts.values, labels=counts.index, autopct='%1.0f%%', startangle=90)
    ax.set_title("Entries with >=1 metric >90% (consolidated rows)")
    savefig("figures/pie_models_with_good_metrics.png")

u_path = "results/uncertainty_predictions.csv"
if os.path.exists(u_path):
    u = pd.read_csv(u_path)
    if "refer_to_optom" in u.columns:
        ref = u["refer_to_optom"].value_counts().sort_index()
        fig, ax = plt.subplots(figsize=(4.5,4.5))
        labels = ["No referral" if k==0 else "Refer to optom" for k in ref.index]
        ax.pie(ref.values, labels=labels, autopct='%1.1f%%', colors=["#2ecc71","#e74c3c"], startangle=90)
        ax.set_title("Referral recommendation (uncertainty intervals)")
        savefig("figures/pie_referral_uncertainty.png")
    if "interval_width" in u.columns:
        fig, ax = plt.subplots(figsize=(6,4))
        ax.hist(u["interval_width"], bins=12, color="#9b59b6", edgecolor='white')
        ax.set_xlabel("90% interval width (D)"); ax.set_ylabel("Count"); ax.set_title("Prediction interval width histogram")
        savefig("figures/hist_interval_width.png")

for name in ["HybridUV2","UV Model v1"]:
    info = preds.get(name,{})
    out = info.get("uv_out")
    if out is not None and "refer" in out.columns:
        ref = out["refer"].value_counts().sort_index()
        fig, ax = plt.subplots(figsize=(4.5,4.5))
        labels = [("Refer" if k else "No refer") for k in ref.index]
        ax.pie(ref.values, labels=labels, autopct='%1.1f%%', startangle=90)
        ax.set_title(f"Referral - {name}")
        safe=name.lower().replace(' ','_')
        savefig(f"figures/pie_referral_{safe}.png")

shap_csv = "results/shap_feature_importance.csv"
if os.path.exists(shap_csv):
    sdf = pd.read_csv(shap_csv)
    if {"feature","mean_abs_shap"}.issubset(sdf.columns):
        sdf = sdf.sort_values("mean_abs_shap", ascending=True)
        fig, ax = plt.subplots(figsize=(7,5))
        ax.barh(sdf["feature"], sdf["mean_abs_shap"], color="#16a085")
        ax.set_xlabel("mean(|SHAP value|)"); ax.set_title("Feature importance (SHAP, from results)")
        savefig("figures/shap_feature_importance_bar.png")

nn_csv = "results/nn_training_history.csv"
if os.path.exists(nn_csv):
    h = pd.read_csv(nn_csv)
    fig, ax = plt.subplots(figsize=(7,4))
    if "loss" in h: ax.plot(h["loss"], label="train loss")
    if "val_loss" in h: ax.plot(h["val_loss"], label="val loss")
    if "mae" in h: ax.plot(h["mae"], label="train mae", ls='--')
    if "val_mae" in h: ax.plot(h["val_mae"], label="val mae", ls='--')
    ax.set_xlabel("Epoch"); ax.set_ylabel("Value"); ax.set_title("Neural network training history"); ax.legend(fontsize=8)
    savefig("figures/nn_training_history.png")

oof_csv = "results/uv_v2_validation_oof.csv"
if os.path.exists(oof_csv):
    oof = pd.read_csv(oof_csv)
    cols_mae = [c for c in ["mae_h","mae_h0","mae_rf","mae_xgb","mae_uv"] if c in oof.columns]
    if cols_mae:
        fig, ax = plt.subplots(figsize=(7,4))
        data = [oof[c].dropna().values for c in cols_mae]
        ax.boxplot(data, labels=[c.replace('mae_','') for c in cols_mae])
        ax.set_ylabel("MAE (D)"); ax.set_title("Pooled OOF fold MAE distributions (UV v2 validation)")
        savefig("figures/uv_v2_validation_oof_mae_boxplot.png")
    cols_r2 = [c for c in ["r2_h","r2_h0","r2_rf","r2_xgb","r2_uv"] if c in oof.columns]
    if cols_r2:
        fig, ax = plt.subplots(figsize=(7,4))
        data = [oof[c].dropna().values for c in cols_r2]
        ax.boxplot(data, labels=[c.replace('r2_','') for c in cols_r2])
        ax.axhline(0.9,color='r',ls='--',lw=1,label='0.90')
        ax.set_ylabel("RÂ²"); ax.set_title("Pooled OOF fold RÂ² distributions (UV v2 validation)"); ax.legend()
        savefig("figures/uv_v2_validation_oof_r2_boxplot.png")

if uvr is not None and {"model","MAE"}.issubset(uvr.columns):
    g = uvr.groupby("model").agg(MAE_mean=("MAE","mean"), MAE_std=("MAE","std"), Acc_mean=("Acc","mean"), R2_mean=("R2","mean")).reset_index()
    fig, ax = plt.subplots(figsize=(7,4))
    ax.bar(g["model"], g["MAE_mean"], yerr=g["MAE_std"].fillna(0), capsize=4, color="#3498db")
    ax.set_ylabel("MAE (D)"); ax.set_title("UV v1 grouped eval (5 repeats) - MAE meanÂ±std")
    ax.tick_params(axis='x', rotation=20)
    savefig("figures/uv_v1_grouped_mae.png")
    fig, ax = plt.subplots(figsize=(7,4))
    ax.bar(g["model"], g["Acc_mean"], color=["#2ecc71" if v>=0.9 else "#95a5a6" for v in g["Acc_mean"]])
    ax.axhline(0.9,color='r',ls='--',lw=1)
    ax.set_ylabel("Accuracy"); ax.set_ylim(0,1.05); ax.set_title("UV v1 grouped eval - Accuracy (>=90% green)")
    ax.tick_params(axis='x', rotation=20)
    for i,v in enumerate(g["Acc_mean"]): ax.text(i,v,f"{v:.3f}",ha='center',va='bottom',fontsize=8)
    savefig("figures/uv_v1_grouped_accuracy.png")

# ---- Feature correlation heatmap (train) ----
try:
    from config import FEATURE_COLS as FCOLS
    corr = pd.DataFrame(X_train, columns=FCOLS).corr()
    fig, ax = plt.subplots(figsize=(8,7))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0,
                square=True, linewidths=0.5, cbar_kws={"shrink":0.8}, ax=ax)
    ax.set_title("Feature correlation heatmap (train)")
    savefig("figures/feature_correlation_heatmap.png")
except Exception as e:
    print("corr err", e)

# ---- Feature distributions by class (train) ----
try:
    from config import FEATURE_COLS as FCOLS
    Xtr_df = pd.DataFrame(X_train, columns=FCOLS)
    Xtr_df["label"] = np.where(y_cls_train == 0, "myopia", "normal")
    key_feats = ["near_accuracy","far_accuracy","near_min_font","far_min_font",
                 "near_response_time","far_response_time","age","A_max"]
    key_feats = [f for f in key_feats if f in Xtr_df.columns]
    n = len(key_feats)
    ncols = 4; nrows = int(np.ceil(n/ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(4*ncols, 3.2*nrows))
    axes = np.array(axes).reshape(-1)
    for i, f in enumerate(key_feats):
        ax = axes[i]
        for lab, col in [("myopia","#e74c3c"), ("normal","#2ecc71")]:
            vals = Xtr_df.loc[Xtr_df["label"]==lab, f].dropna()
            ax.hist(vals, bins=12, alpha=0.55, label=lab, color=col, edgecolor="white")
        ax.set_title(f, fontsize=10); ax.legend(fontsize=7)
    for j in range(i+1, len(axes)):
        axes[j].axis("off")
    fig.suptitle("Feature distributions by class (train)", y=1.00)
    savefig("figures/feature_distributions_by_class.png")
except Exception as e:
    print("featdist err", e)

# ---- Calibration curves ----
try:
    from sklearn.calibration import calibration_curve
    fig, ax = plt.subplots(figsize=(6,6))
    has_cal = False
    for name, info in preds.items():
        pp = info.get("proba")
        if pp is None or np.asarray(pp).ndim != 2: continue
        try:
            # probability of class 1 (normal) vs y_cls_test==1
            prob = np.asarray(pp)[:, 1]
            frac, mean = calibration_curve(y_cls_test, prob, n_bins=8, strategy="quantile")
            ax.plot(mean, frac, marker="o", label=name, linewidth=1.5)
            has_cal = True
        except Exception:
            pass
    if has_cal:
        ax.plot([0,1],[0,1],"k--",lw=1,label="perfect")
        ax.set_xlabel("Mean predicted probability (normal)"); ax.set_ylabel("Fraction of normal")
        ax.set_title("Calibration curves (positive = normal)"); ax.legend(fontsize=8)
        savefig("figures/calibration_curves.png")
except Exception as e:
    print("calib err", e)

# ---- Sphere distribution: actual vs best predicted ----
try:
    best_name = None; best_mae = 1e9
    for name, info in preds.items():
        if "reg" not in info: continue
        mae = mean_absolute_error(y_reg_test, info["reg"])
        if mae < best_mae: best_mae, best_name = mae, name
    if best_name:
        fig, ax = plt.subplots(figsize=(7,4.5))
        ax.hist(y_reg_test, bins=14, alpha=0.6, label="Actual sphere", color="#2c3e50", edgecolor="white")
        ax.hist(preds[best_name]["reg"], bins=14, alpha=0.6, label=f"Predicted ({best_name})", color="#e67e22", edgecolor="white")
        ax.set_xlabel("Sphere (D)"); ax.set_ylabel("Count")
        ax.set_title(f"Sphere distribution: actual vs predicted ({best_name}, MAE={best_mae:.3f}D)")
        ax.legend(); savefig("figures/sphere_distribution_actual_vs_pred.png")
except Exception as e:
    print("sphdist err", e)

# ---- Near vs far accuracy scatter (test, colored by class) ----
try:
    from config import FEATURE_COLS as FCOLS
    if "near_accuracy" in FCOLS and "far_accuracy" in FCOLS:
        i_n = FCOLS.index("near_accuracy"); i_f = FCOLS.index("far_accuracy")
        fig, ax = plt.subplots(figsize=(6,5))
        for lab, col, name in [(0,"#e74c3c","myopia"),(1,"#2ecc71","normal")]:
            mask = y_cls_test == lab
            ax.scatter(X_test[mask, i_n], X_test[mask, i_f], alpha=0.7, c=col, label=name, edgecolors="white")
        lims = [min(X_test[:,i_n].min(), X_test[:,i_f].min())-0.05,
                max(X_test[:,i_n].max(), X_test[:,i_f].max())+0.05]
        ax.plot(lims, lims, "k--", lw=1, label="y = x")
        ax.set_xlabel("Near accuracy (40 cm)"); ax.set_ylabel("Far accuracy (80 cm)")
        ax.set_title("Near vs Far accuracy by class (test)"); ax.legend()
        savefig("figures/near_vs_far_accuracy_scatter.png")
except Exception as e:
    print("scatter err", e)

# ---- Overlay absolute-error histogram for all regressors ----
try:
    fig, ax = plt.subplots(figsize=(8,5))
    palette = ["#2c3e50","#e74c3c","#2980b6","#8e44ad","#16a085"]
    any_plotted = False
    for i, (name, info) in enumerate(preds.items()):
        if "reg" not in info: continue
        err = np.abs(np.asarray(info["reg"], float) - y_reg_test)
        ax.hist(err, bins=14, alpha=0.45, label=f"{name} (med={np.median(err):.2f})",
                color=palette[i % len(palette)], edgecolor="white")
        any_plotted = True
    if any_plotted:
        ax.set_xlabel("Absolute error (D)"); ax.set_ylabel("Count")
        ax.set_title("Absolute error distributions - all regressors (test)"); ax.legend(fontsize=8)
        savefig("figures/abs_error_all_models_hist.png")
except Exception as e:
    print("overlay err", e)

print("Figures generated in figures/. Done.")
