"""
Regenerate the full research-paper figure set from the all-958 run outputs.

Reads:
  results/all958_dataset.csv
  results/all958_metrics.csv           (protocol = cv | holdout)
  results/all958_predictions.csv       (split   = cv | holdout, y_proba)
  results/all958_feature_importance.csv

Writes into figures/ (all958_* = 25 figures; uv_v2_* written by run_uv_v2.py):
  Dataset overview : class_distribution, participants_overview, age_distribution,
                     feature_distributions, feature_violins, correlation_heatmap,
                     missingness, near_vs_far
  Performance      : model_comparison, confusion_matrices, roc_curves, pr_curves,
                     calibration, probability_histograms, threshold_sweep,
                     accuracy_by_fold, fold_metrics_box, auc_by_fold
  Feature analysis : feature_importance, feature_importance_comparison,
                     shap_summary
  Errors / QC      : error_analysis, confidence_vs_accuracy, pca_scatter,
                     metrics_summary

Usage:
  python src/visualise_all958.py
"""

import os
import sys
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from sklearn.metrics import (
    roc_curve, auc, roc_auc_score, confusion_matrix,
    precision_recall_curve, average_precision_score, precision_score,
    recall_score, f1_score, accuracy_score,
)
from sklearn.calibration import calibration_curve
from sklearn.inspection import permutation_importance
from sklearn.decomposition import PCA
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
import xgboost as xgb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import FEATURE_COLS, RANDOM_STATE
from run_all958 import make_pipelines, OUT_DIR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(ROOT, 'figures')

plt.rcParams.update({'figure.dpi': 150, 'font.size': 10})
COLORS = {'Logistic Regression': '#4C72B0',
          'Random Forest': '#55A868',
          'XGBoost': '#C44E52'}
CLASS_COLORS = {'myopia': '#C44E52', 'normal': '#55A868'}
PROTOCOL_LABEL = {'cv': '5-fold grouped CV (out-of-fold)',
                  'holdout': 'Held-out test (80/20, 86 participants)'}


def savefig(name):
    path = os.path.join(FIG_DIR, name)
    plt.tight_layout()
    plt.savefig(path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: figures/{name}")


# ══ Dataset overview ═════════════════════════════════════════════════════════

def figure_class_distribution(data):
    counts = data['label'].value_counts()
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    wedges, texts, autotexts = ax.pie(
        counts.values, labels=[f'{k}\n(n={v})' for k, v in counts.items()],
        autopct='%1.1f%%', startangle=90,
        colors=[CLASS_COLORS[k] for k in counts.index],
        explode=(0.03, 0.03))
    for t in autotexts:
        t.set_fontsize(11)
    ax.set_title('All-958 dataset class distribution (per eye)')
    savefig('all958_class_distribution.png')


def figure_participants_overview(data):
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    sizes = data.groupby('group').size()
    axes[0].hist(sizes, bins=np.arange(0.5, sizes.max() + 1.5, 1),
                 color='#4C72B0', edgecolor='white')
    axes[0].set_xlabel('Eyes per participant')
    axes[0].set_ylabel('Participants')
    axes[0].set_title(f'Eyes per participant (n={len(sizes)} groups)')
    axes[0].grid(alpha=0.3)

    eyes = data['label'].value_counts()
    pids = {lab: data.loc[data['label'] == lab, 'participant_id'].nunique()
            for lab in eyes.index}
    x = np.arange(len(eyes))
    axes[1].bar(x - 0.2, eyes.values, 0.4, label='Eyes', color='#4C72B0')
    axes[1].bar(x + 0.2, list(pids.values()), 0.4, label='Participants',
                color='#55A868')
    for i, v in enumerate(eyes.values):
        axes[1].text(i - 0.2, v + 8, str(v), ha='center', fontsize=9)
    for i, v in enumerate(pids.values()):
        axes[1].text(i + 0.2, v + 8, str(v), ha='center', fontsize=9)
    axes[1].set_xticks(x, eyes.index)
    axes[1].set_ylabel('Count')
    axes[1].set_title('Eyes and participants per class')
    axes[1].legend()
    axes[1].grid(axis='y', alpha=0.3)
    savefig('all958_participants_overview.png')


def figure_age_distribution(data):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    known = data['age'].notna()
    for label in ('myopia', 'normal'):
        vals = data.loc[known & (data['label'] == label), 'age'].astype(float)
        ax.hist(vals, bins=25, alpha=0.6, density=True,
                color=CLASS_COLORS[label],
                label=f'{label} (n={len(vals)})')
    ax.set_xlabel('Age (years)')
    ax.set_ylabel('Density')
    ax.set_title(f'Age distribution by class — known for '
                 f'{known.sum()}/{len(data)} eyes')
    ax.legend()
    ax.grid(alpha=0.3)
    savefig('all958_age_distribution.png')


def figure_feature_distributions(data):
    feats = ['far_accuracy', 'near_accuracy', 'near_response_time',
             'far_response_time', 'near_min_font', 'latency_slope']
    fig, axes = plt.subplots(2, 3, figsize=(12, 7))
    for ax, f in zip(axes.ravel(), feats):
        for label in ('myopia', 'normal'):
            vals = data.loc[data['label'] == label, f].dropna().astype(float)
            ax.hist(vals, bins=30, alpha=0.55, color=CLASS_COLORS[label],
                    label=label, density=True)
        ax.set_title(f)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
    fig.suptitle('Key feature distributions by class (N=958 eyes)', y=1.0)
    savefig('all958_feature_distributions.png')


def figure_feature_violins(data):
    feats = list(FEATURE_COLS)
    n = len(feats)
    ncol, nrow = 4, int(np.ceil(n / 4))
    fig, axes = plt.subplots(nrow, ncol, figsize=(14, 3.2 * nrow))
    for ax, f in zip(axes.ravel(), feats):
        vals = [data.loc[data['label'] == lab, f].dropna().astype(float)
                for lab in ('normal', 'myopia')]
        vp = ax.violinplot(vals, showmedians=True, showextrema=False)
        for body, lab in zip(vp['bodies'], ('normal', 'myopia')):
            body.set_facecolor(CLASS_COLORS[lab])
            body.set_alpha(0.65)
        ax.set_xticks([1, 2], ['normal', 'myopia'], fontsize=8)
        ax.set_title(f, fontsize=9)
        ax.grid(axis='y', alpha=0.3)
    for ax in axes.ravel()[n:]:
        ax.axis('off')
    fig.suptitle('Feature distributions by class (violin + median)', y=1.0)
    savefig('all958_feature_violins.png')


def figure_correlation_heatmap(data):
    cols = list(FEATURE_COLS) + ['y']
    corr = data[cols].astype(float).corr()
    labels = [c if c != 'y' else 'myopia (y)' for c in corr.columns]
    fig, ax = plt.subplots(figsize=(9, 7.5))
    im = ax.imshow(corr.values, cmap='RdBu_r', vmin=-1, vmax=1)
    ax.set_xticks(range(len(cols)), labels, rotation=45, ha='right')
    ax.set_yticks(range(len(cols)), labels)
    for i in range(len(cols)):
        for j in range(len(cols)):
            v = corr.values[i, j]
            ax.text(j, i, f'{v:.2f}', ha='center', va='center', fontsize=7,
                    color='white' if abs(v) > 0.55 else 'black')
    fig.colorbar(im, fraction=0.046, label='Pearson r')
    ax.set_title('Feature correlation with target (myopia = 1)')
    savefig('all958_correlation_heatmap.png')


def figure_missingness(data):
    miss = {f: 100 * data[f].isna().mean() for f in FEATURE_COLS}
    s = pd.Series(miss).sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.barh(s.index, s.values, color='#4C72B0')
    for i, v in enumerate(s.values):
        ax.text(v + 0.4, i, f'{v:.1f}%', va='center', fontsize=8)
    ax.set_xlabel('Missing (%)')
    ax.set_title('Missingness per feature (N=958)')
    ax.set_xlim(0, max(s.values.max() * 1.25, 5))
    ax.grid(axis='x', alpha=0.3)
    savefig('all958_missingness.png')


def figure_near_vs_far(data):
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    for label in ('normal', 'myopia'):
        sub = data[data['label'] == label]
        ax.scatter(sub['near_accuracy'], sub['far_accuracy'],
                   s=14, alpha=0.5, color=CLASS_COLORS[label], label=label)
    lim = [0, 1.02]
    ax.plot(lim, lim, 'k--', lw=1, label='equal accuracy')
    ax.set_xlabel('Near-task accuracy')
    ax.set_ylabel('Far-task accuracy')
    ax.set_title('Far vs near accuracy (myopia: far drops)')
    ax.legend()
    ax.grid(alpha=0.3)
    savefig('all958_near_vs_far.png')


# ══ Model performance ════════════════════════════════════════════════════════

def figure_model_comparison(metrics):
    models = list(COLORS)
    protocols = ['cv', 'holdout']
    x = np.arange(len(models))
    w = 0.13
    fig, ax = plt.subplots(figsize=(9, 4.8))
    metric_cols = [('accuracy', 'Accuracy', '#4C72B0'),
                   ('f1_myopia', 'F1 (myopia)', '#55A868'),
                   ('roc_auc', 'ROC AUC', '#C44E52')]
    k = 0
    for proto in protocols:
        for mcol, mname, color in metric_cols:
            vals = []
            for m in models:
                row = metrics[(metrics['protocol'] == proto)
                              & (metrics['model'] == m)]
                vals.append(row[mcol].iloc[0] if len(row) else np.nan)
            off = (k - 2) * w
            bars = ax.bar(x + off, vals, w, color=color, alpha=0.9 if proto == 'cv' else 0.45,
                          hatch='' if proto == 'cv' else '//',
                          edgecolor='black', linewidth=0.4,
                          label=f'{mname} ({proto})' if k % 3 == 0 else None)
            for xi, v in zip(x + off, vals):
                ax.text(xi, v + 0.004, f'{v:.3f}', ha='center', fontsize=6.5,
                        rotation=90)
            k += 1
    # manual legend: colors = metric, hatch = protocol
    from matplotlib.patches import Patch
    handles = [Patch(facecolor=c, label=n) for _, n, c in metric_cols]
    handles += [Patch(facecolor='gray', label='solid = CV'),
                Patch(facecolor='gray', hatch='//', label='hatched = holdout')]
    ax.set_xticks(x, models, rotation=12, ha='right')
    ax.set_ylim(0.85, 1.03)
    ax.set_ylabel('Score')
    ax.set_title('Model comparison — grouped CV vs held-out test (N=958)')
    ax.legend(handles=handles, loc='lower right', fontsize=8, ncol=2)
    ax.grid(axis='y', alpha=0.3)
    savefig('all958_model_comparison.png')


def figure_confusion_matrices(preds, metrics):
    models = list(COLORS)
    fig, axes = plt.subplots(2, 3, figsize=(12, 7.2))
    for r, proto in enumerate(['cv', 'holdout']):
        for c, model in enumerate(models):
            ax = axes[r, c]
            sub = preds[(preds['split'] == proto) & (preds['model'] == model)]
            cm = confusion_matrix(sub['y_true'], sub['y_pred'])
            im = ax.imshow(cm, cmap='Blues')
            ax.set_xticks([0, 1], ['normal', 'myopia'])
            ax.set_yticks([0, 1], ['normal', 'myopia'])
            ax.set_xlabel('Predicted')
            if c == 0:
                ax.set_ylabel('Actual')
            mrow = metrics[(metrics['protocol'] == proto)
                           & (metrics['model'] == model)].iloc[0]
            ax.set_title(f'{model}\n{proto}: acc={mrow["accuracy"]:.3f}, '
                         f'AUC={mrow["roc_auc"]:.3f}', fontsize=9)
            for i in range(2):
                for j in range(2):
                    ax.text(j, i, str(cm[i, j]), ha='center', va='center',
                            fontsize=13,
                            color='white' if cm[i, j] > cm.max() / 2 else 'black')
    fig.suptitle('Confusion matrices — CV (top) vs held-out test (bottom)',
                 y=1.0)
    savefig('all958_confusion_matrices.png')


def figure_roc(preds, metrics):
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    for ax, proto in zip(axes, ['cv', 'holdout']):
        for model in COLORS:
            sub = preds[(preds['split'] == proto) & (preds['model'] == model)]
            fpr, tpr, _ = roc_curve(sub['y_true'], sub['y_proba'])
            mrow = metrics[(metrics['protocol'] == proto)
                           & (metrics['model'] == model)].iloc[0]
            ax.plot(fpr, tpr, color=COLORS[model], lw=2,
                    label=f'{model} (AUC = {mrow["roc_auc"]:.4f})')
        ax.plot([0, 1], [0, 1], 'k--', lw=1, label='Chance')
        ax.set_xlabel('False Positive Rate')
        ax.set_ylabel('True Positive Rate')
        ax.set_title(PROTOCOL_LABEL[proto])
        ax.legend(loc='lower right', fontsize=8)
        ax.grid(alpha=0.3)
    fig.suptitle('ROC curves', y=1.0)
    savefig('all958_roc_curves.png')


def figure_pr_curves(preds):
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    for ax, proto in zip(axes, ['cv', 'holdout']):
        for model in COLORS:
            sub = preds[(preds['split'] == proto) & (preds['model'] == model)]
            p, r, _ = precision_recall_curve(sub['y_true'], sub['y_proba'])
            ap = average_precision_score(sub['y_true'], sub['y_proba'])
            ax.plot(r, p, color=COLORS[model], lw=2,
                    label=f'{model} (AP = {ap:.4f})')
        base = sub['y_true'].mean()
        ax.axhline(base, color='k', ls='--', lw=1,
                   label=f'baseline ({base:.2f})')
        ax.set_xlabel('Recall')
        ax.set_ylabel('Precision')
        ax.set_title(PROTOCOL_LABEL[proto])
        ax.legend(loc='lower left', fontsize=8)
        ax.grid(alpha=0.3)
    fig.suptitle('Precision–recall curves (myopia = positive)', y=1.0)
    savefig('all958_pr_curves.png')


def figure_calibration(preds):
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    for ax, proto in zip(axes, ['cv', 'holdout']):
        for model in COLORS:
            sub = preds[(preds['split'] == proto) & (preds['model'] == model)]
            frac, mean = calibration_curve(sub['y_true'], sub['y_proba'],
                                           n_bins=8, strategy='uniform')
            ax.plot(mean, frac, marker='o', color=COLORS[model], lw=2,
                    label=model)
        ax.plot([0, 1], [0, 1], 'k--', lw=1, label='perfect')
        ax.set_xlabel('Mean predicted probability')
        ax.set_ylabel('Fraction of positives')
        ax.set_title(PROTOCOL_LABEL[proto])
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
    fig.suptitle('Calibration (reliability) curves', y=1.0)
    savefig('all958_calibration.png')


def figure_probability_histograms(preds):
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, model in zip(axes, COLORS):
        sub = preds[(preds['split'] == 'cv') & (preds['model'] == model)]
        for label in (0, 1):
            vals = sub.loc[sub['y_true'] == label, 'y_proba']
            ax.hist(vals, bins=30, alpha=0.6, density=True,
                    color=CLASS_COLORS['myopia' if label else 'normal'],
                    label=f'true {"myopia" if label else "normal"}')
        ax.set_xlabel('P(myopia)')
        ax.set_ylabel('Density')
        ax.set_title(model)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
    fig.suptitle('Predicted probability distributions (out-of-fold)', y=1.0)
    savefig('all958_probability_histograms.png')


def figure_threshold_sweep(preds):
    sub = preds[(preds['split'] == 'cv') & (preds['model'] == 'Random Forest')]
    yt, pr = sub['y_true'].values, sub['y_proba'].values
    ths = np.linspace(0.05, 0.95, 91)
    rows = []
    for t in ths:
        yp = (pr >= t).astype(int)
        rows.append({
            'threshold': t,
            'accuracy': accuracy_score(yt, yp),
            'precision': precision_score(yt, yp, zero_division=0),
            'recall': recall_score(yt, yp, zero_division=0),
            'f1': f1_score(yt, yp, zero_division=0),
        })
    s = pd.DataFrame(rows)
    best = s.loc[s['f1'].idxmax()]
    fig, ax = plt.subplots(figsize=(7.5, 5))
    for col, color in (('accuracy', '#4C72B0'), ('precision', '#55A868'),
                       ('recall', '#DD8452'), ('f1', '#C44E52')):
        ax.plot(s['threshold'], s[col], lw=2, color=color, label=col)
    ax.axvline(best['threshold'], color='k', ls=':', lw=1.2)
    ax.annotate(f"best F1={best['f1']:.3f}\n@ thr={best['threshold']:.2f}",
                xy=(best['threshold'], best['f1']),
                xytext=(best['threshold'] + 0.08, best['f1'] - 0.08),
                arrowprops=dict(arrowstyle='->', lw=1))
    ax.set_xlabel('Decision threshold on P(myopia)')
    ax.set_ylabel('Score')
    ax.set_title('Random Forest threshold sweep (out-of-fold)')
    ax.legend()
    ax.grid(alpha=0.3)
    savefig('all958_threshold_sweep.png')


def figure_accuracy_by_fold(preds):
    cvp = preds[preds['split'] == 'cv']
    fold_acc = (cvp.groupby(['model', 'fold'])
                .apply(lambda g: (g['y_true'] == g['y_pred']).mean(),
                       include_groups=False)
                .reset_index(name='accuracy'))
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    for model, sub in fold_acc.groupby('model'):
        ax.plot(sub['fold'], sub['accuracy'], marker='o', lw=2,
                color=COLORS[model], label=model)
    ax.set_xticks(sorted(fold_acc['fold'].unique()))
    ax.set_xlabel('CV fold')
    ax.set_ylabel('Accuracy')
    ax.set_ylim(0.85, 1.0)
    ax.set_title('Per-fold accuracy (participant-grouped 5-fold CV)')
    ax.legend()
    ax.grid(alpha=0.3)
    savefig('all958_accuracy_by_fold.png')


def figure_auc_by_fold(preds):
    cvp = preds[preds['split'] == 'cv']
    rows = []
    for (model, fold), g in cvp.groupby(['model', 'fold']):
        rows.append({'model': model, 'fold': fold,
                     'auc': roc_auc_score(g['y_true'], g['y_proba'])})
    f = pd.DataFrame(rows)
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    for model in COLORS:
        sub = f[f['model'] == model]
        ax.plot(sub['fold'], sub['auc'], marker='s', lw=2,
                color=COLORS[model], label=model)
    ax.set_xticks(sorted(f['fold'].unique()))
    ax.set_xlabel('CV fold')
    ax.set_ylabel('ROC AUC')
    ax.set_ylim(0.9, 1.005)
    ax.set_title('Per-fold ROC AUC (participant-grouped 5-fold CV)')
    ax.legend(loc='lower right')
    ax.grid(alpha=0.3)
    savefig('all958_auc_by_fold.png')


def figure_fold_metrics_box(preds):
    cvp = preds[preds['split'] == 'cv']
    metrics_fn = {
        'Accuracy': lambda g: (g['y_true'] == g['y_pred']).mean(),
        'F1 (myopia)': lambda g: f1_score(g['y_true'], g['y_pred']),
        'ROC AUC': lambda g: roc_auc_score(g['y_true'], g['y_proba']),
    }
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    for ax, (mname, fn) in zip(axes, metrics_fn.items()):
        data_bp, labels = [], []
        for model in COLORS:
            vals = [fn(g) for _, g in
                    cvp[cvp['model'] == model].groupby('fold')]
            data_bp.append(vals)
            labels.append(model)
        bp = ax.boxplot(data_bp, labels=labels, patch_artist=True,
                        showmeans=True)
        for patch, model in zip(bp['boxes'], labels):
            patch.set_facecolor(COLORS[model])
            patch.set_alpha(0.6)
        ax.set_title(mname)
        ax.grid(axis='y', alpha=0.3)
        ax.tick_params(axis='x', rotation=12)
    fig.suptitle('Distribution of per-fold metrics (5 folds)', y=1.0)
    savefig('all958_fold_metrics_box.png')


def figure_metrics_summary(metrics):
    cols = ['protocol', 'model', 'n', 'accuracy', 'balanced_accuracy',
            'precision_myopia', 'recall_myopia', 'f1_myopia', 'roc_auc']
    tab = metrics[cols].copy()
    for c in cols[3:]:
        tab[c] = tab[c].map(lambda v: f'{v:.4f}')
    tab = tab.rename(columns={
        'protocol': 'Protocol', 'model': 'Model', 'n': 'N',
        'accuracy': 'Accuracy', 'balanced_accuracy': 'Bal. Acc',
        'precision_myopia': 'Precision', 'recall_myopia': 'Recall',
        'f1_myopia': 'F1', 'roc_auc': 'AUC'})
    fig, ax = plt.subplots(figsize=(11, 3.2))
    ax.axis('off')
    tbl = ax.table(cellText=tab.values, colLabels=tab.columns,
                   cellLoc='center', loc='center')
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(9)
    tbl.scale(1, 1.6)
    for (r, c), cell in tbl.get_celld().items():
        if r == 0:
            cell.set_facecolor('#4C72B0')
            cell.set_text_props(color='white', weight='bold')
        elif r % 2 == 0:
            cell.set_facecolor('#F2F2F2')
    ax.set_title('All-958 classification results (CV + held-out test)',
                 pad=18)
    savefig('all958_metrics_summary.png')


# ══ Feature analysis ═════════════════════════════════════════════════════════

def figure_feature_importance(imp):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.barh(imp['feature'][::-1], imp['importance'][::-1], color='#4C72B0')
    for i, v in enumerate(imp['importance'][::-1]):
        ax.text(v + 0.003, i, f'{v:.3f}', va='center', fontsize=8)
    ax.set_xlabel('Importance (Gini)')
    ax.set_title('Random Forest feature importance (trained on all 958 eyes)')
    ax.grid(axis='x', alpha=0.3)
    savefig('all958_feature_importance.png')


def figure_feature_importance_comparison(data, splits, imp):
    X, y = data[FEATURE_COLS].values, data['y'].values
    tr, te = splits['idx_train'], splits['idx_test']

    rf = RandomForestClassifier(n_estimators=300, class_weight='balanced_subsample',
                                random_state=RANDOM_STATE, n_jobs=-1)
    rf.fit(SimpleImputer(strategy='median').fit_transform(X[tr]), y[tr])
    rf_imp = pd.Series(rf.feature_importances_, index=FEATURE_COLS)

    xgb_imp_model = xgb.XGBClassifier(
        n_estimators=300, max_depth=5, learning_rate=0.05,
        subsample=0.9, colsample_bytree=0.9, random_state=RANDOM_STATE,
        eval_metric='logloss', n_jobs=-1)
    xgb_imp_model.fit(SimpleImputer(strategy='median').fit_transform(X[tr]), y[tr])
    xgb_imp = pd.Series(xgb_imp_model.feature_importances_, index=FEATURE_COLS)

    pipe = make_pipelines()['Random Forest']
    pipe.fit(X[tr], y[tr])
    perm = permutation_importance(pipe, X[te], y[te], n_repeats=10,
                                  random_state=RANDOM_STATE, scoring='roc_auc',
                                  n_jobs=-1)
    perm_imp = pd.Series(perm.importances_mean, index=FEATURE_COLS)

    order = rf_imp.sort_values(ascending=False).index
    fig, ax = plt.subplots(figsize=(9, 5.5))
    yv = np.arange(len(order))
    ax.barh(yv - 0.25, rf_imp[order], 0.25, label='RF (Gini)', color='#55A868')
    ax.barh(yv, xgb_imp[order], 0.25, label='XGBoost (gain)', color='#C44E52')
    ax.barh(yv + 0.25, perm_imp[order], 0.25,
            label='RF permutation ΔAUC (holdout)', color='#4C72B0')
    ax.set_yticks(yv, order)
    ax.invert_yaxis()
    ax.set_xlabel('Importance')
    ax.set_title('Feature importance agreement across methods')
    ax.legend(fontsize=8)
    ax.grid(axis='x', alpha=0.3)
    savefig('all958_feature_importance_comparison.png')


def figure_shap_summary(data):
    import shap
    X = data[FEATURE_COLS].values
    y = data['y'].values
    Xi = SimpleImputer(strategy='median').fit_transform(X)
    model = xgb.XGBClassifier(
        n_estimators=300, max_depth=5, learning_rate=0.05,
        subsample=0.9, colsample_bytree=0.9, random_state=RANDOM_STATE,
        eval_metric='logloss', n_jobs=-1).fit(Xi, y)

    # shap 0.45 TreeExplainer can't parse xgboost 3.x base_score — use the
    # booster's native pred_contribs (same TreeSHAP values) instead.
    raw = model.get_booster().predict(xgb.DMatrix(Xi), pred_contribs=True)
    sv = raw[:, :-1]

    shap.summary_plot(sv, Xi, feature_names=list(FEATURE_COLS),
                      show=False, max_display=11)
    plt.title('SHAP — XGBoost myopia classifier (all 958 eyes)')
    savefig('all958_shap_summary.png')

    shap.summary_plot(sv, Xi, feature_names=list(FEATURE_COLS),
                      plot_type='bar', show=False, max_display=11)
    plt.title('Mean |SHAP| — feature ranking')
    savefig('all958_shap_bar.png')


# ══ Error analysis / QC ══════════════════════════════════════════════════════

def figure_error_analysis(preds):
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2))
    cvp = preds[(preds['split'] == 'cv') & (preds['model'] == 'Random Forest')]
    err = cvp[cvp['y_true'] != cvp['y_pred']]
    correct = [int(((cvp['y_true'] == 0) & (cvp['y_pred'] == 0)).sum()),
               int(((cvp['y_true'] == 1) & (cvp['y_pred'] == 1)).sum())]
    wrong = [int(((cvp['y_true'] == 0) & (cvp['y_pred'] == 1)).sum()),
             int(((cvp['y_true'] == 1) & (cvp['y_pred'] == 0)).sum())]
    x = np.arange(2)
    axes[0].bar(x - 0.2, correct, 0.4, label='correct', color='#55A868')
    axes[0].bar(x + 0.2, wrong, 0.4, label='misclassified', color='#C44E52')
    axes[0].set_xticks(x, ['true normal', 'true myopia'])
    axes[0].set_ylabel('Eyes')
    axes[0].set_title(f'RF out-of-fold outcomes ({len(err)} errors)')
    axes[0].legend()
    axes[0].grid(axis='y', alpha=0.3)

    conf = np.maximum(cvp['y_proba'], 1 - cvp['y_proba'])
    ok = (cvp['y_pred'] == cvp['y_true']).values
    axes[1].hist(conf[ok], bins=25, alpha=0.6, density=True,
                 color='#55A868', label=f'correct (mean={conf[ok].mean():.3f})')
    if (~ok).any():
        axes[1].hist(conf[~ok], bins=25, alpha=0.6, density=True,
                     color='#C44E52',
                     label=f'wrong (mean={conf[~ok].mean():.3f})')
    axes[1].set_xlabel('Confidence (max P)')
    axes[1].set_ylabel('Density')
    axes[1].set_title('Prediction confidence: correct vs wrong')
    axes[1].legend(fontsize=8)
    axes[1].grid(alpha=0.3)
    savefig('all958_error_analysis.png')


def figure_confidence_vs_accuracy(preds):
    cvp = preds[(preds['split'] == 'cv') & (preds['model'] == 'Random Forest')]
    conf = np.maximum(cvp['y_proba'], 1 - cvp['y_proba']).values
    correct = (cvp['y_pred'] == cvp['y_true']).values
    bins = np.linspace(0.5, 1.0, 21)
    idx = np.digitize(conf, bins) - 1
    accs, mids, ns = [], [], []
    for b in range(len(bins) - 1):
        m = idx == b
        if m.sum() >= 5:
            accs.append(correct[m].mean())
            mids.append((bins[b] + bins[b + 1]) / 2)
            ns.append(int(m.sum()))
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.plot(mids, accs, marker='o', color='#4C72B0', lw=2,
            label='empirical accuracy')
    ax.plot([0.5, 1], [0.5, 1], 'k--', lw=1, label='perfect')
    ax.scatter(mids, accs, s=[n / 3 for n in ns], color='#4C72B0',
               alpha=0.3)
    ax.set_xlabel('Prediction confidence (max P)')
    ax.set_ylabel('Empirical accuracy')
    ax.set_title('Confidence vs accuracy (RF, out-of-fold; '
                 'marker size = n)')
    ax.legend()
    ax.grid(alpha=0.3)
    savefig('all958_confidence_vs_accuracy.png')


def figure_pca_scatter(data, preds):
    X = data[FEATURE_COLS].values
    Xi = SimpleImputer(strategy='median').fit_transform(X)
    Xs = StandardScaler().fit_transform(Xi)
    pc = PCA(n_components=2, random_state=RANDOM_STATE).fit_transform(Xs)
    var = PCA(n_components=2, random_state=RANDOM_STATE).fit(Xs).explained_variance_ratio_

    cvp = preds[(preds['split'] == 'cv') & (preds['model'] == 'Random Forest')].set_index('row')
    wrong = set(cvp.index[cvp['y_true'] != cvp['y_pred']])

    fig, ax = plt.subplots(figsize=(7.5, 6))
    for label in ('normal', 'myopia'):
        m = (data['label'] == label).values
        ax.scatter(pc[m, 0], pc[m, 1], s=12, alpha=0.45,
                   color=CLASS_COLORS[label], label=label)
    if wrong:
        wi = sorted(wrong)
        ax.scatter(pc[wi, 0], pc[wi, 1], s=70, facecolors='none',
                   edgecolors='black', linewidths=1.4,
                   label=f'RF misclassified (n={len(wi)})')
    ax.set_xlabel(f'PC1 ({var[0] * 100:.1f}% var)')
    ax.set_ylabel(f'PC2 ({var[1] * 100:.1f}% var)')
    ax.set_title('PCA of standardized features (errors circled)')
    ax.legend()
    ax.grid(alpha=0.3)
    savefig('all958_pca_scatter.png')


# ══ Main ═════════════════════════════════════════════════════════════════════

def main():
    os.makedirs(FIG_DIR, exist_ok=True)
    data = pd.read_csv(os.path.join(OUT_DIR, 'all958_dataset.csv'))
    metrics = pd.read_csv(os.path.join(OUT_DIR, 'all958_metrics.csv'))
    preds = pd.read_csv(os.path.join(OUT_DIR, 'all958_predictions.csv'))
    imp = pd.read_csv(os.path.join(OUT_DIR, 'all958_feature_importance.csv'))
    splits = joblib.load(os.path.join(ROOT, 'data', 'all958_splits.pkl'))

    # ── dataset overview ─────────────────────────────────────────────────────
    figure_class_distribution(data)
    figure_participants_overview(data)
    figure_age_distribution(data)
    figure_feature_distributions(data)
    figure_feature_violins(data)
    figure_correlation_heatmap(data)
    figure_missingness(data)
    figure_near_vs_far(data)

    # ── performance ──────────────────────────────────────────────────────────
    figure_model_comparison(metrics)
    figure_confusion_matrices(preds, metrics)
    figure_roc(preds, metrics)
    figure_pr_curves(preds)
    figure_calibration(preds)
    figure_probability_histograms(preds)
    figure_threshold_sweep(preds)
    figure_accuracy_by_fold(preds)
    figure_auc_by_fold(preds)
    figure_fold_metrics_box(preds)
    figure_metrics_summary(metrics)

    # ── feature analysis ─────────────────────────────────────────────────────
    figure_feature_importance(imp)
    figure_feature_importance_comparison(data, splits, imp)
    figure_shap_summary(data)

    # ── errors / QC ──────────────────────────────────────────────────────────
    figure_error_analysis(preds)
    figure_confidence_vs_accuracy(preds)
    figure_pca_scatter(data, preds)

    n = len([f for f in os.listdir(FIG_DIR) if f.endswith('.png')])
    print(f"\nDone — {n} PNGs now in figures/")


if __name__ == '__main__':
    main()
