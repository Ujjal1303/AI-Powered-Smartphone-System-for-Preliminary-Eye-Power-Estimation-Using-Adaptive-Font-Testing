import pandas as pd, numpy as np, json, warnings
from pathlib import Path
warnings.filterwarnings("ignore")
ROOT=Path.cwd(); OUT=ROOT/'results/phase4_1_resolution'
# stat consistency
pred=pd.read_csv(ROOT/'results/phase3_full_run1/predictions/outer_test_predictions_all.csv')
from scipy.stats import wilcoxon, binomtest

def participant_table(task):
    t=pred[pred.task==task]
    if task=='reg':
        p=t.groupby(['participant_id','model']).apply(lambda g: pd.Series({'metric':np.mean(np.abs(g.y_pred-g.y_true))})).reset_index()
        return p.pivot(index='participant_id',columns='model',values='metric')
    else:
        p=t.groupby(['participant_id','model']).apply(lambda g: pd.Series({'metric':np.mean(g.y_pred==g.y_true)})).reset_index()
        return p.pivot(index='participant_id',columns='model',values='metric')

rows=[]
for task,metric in [('reg','MAE'),('cls','Accuracy')]:
    tab=participant_table(task)
    a=tab['UV1'].astype(float); b=tab['UV2'].astype(float)
    diff=a-b; n=len(diff)
    mean=float(diff.mean())
    rng=np.random.default_rng(42)
    boots=[np.mean(rng.choice(diff.values,size=n,replace=True)) for _ in range(2000)]
    ci_lo,ci_hi=float(np.quantile(boots,0.025)), float(np.quantile(boots,0.975))
    # method A: scipy default (wilcox, zero_method='wilcox', correction=False) as Phase 3 used
    stat_a,p_a=wilcoxon(a,b,zero_method='wilcox',correction=False,alternative='two-sided')
    # method B: zero_method='pratt' (includes zeros in ranking, different)
    stat_b,p_b=wilcoxon(a,b,zero_method='pratt',correction=False,alternative='two-sided')
    # method C: drop zeros, exact where possible
    nz=diff[diff!=0]
    if len(nz)>0:
        try: stat_c,p_c=wilcoxon(a[diff!=0],b[diff!=0],correction=False,alternative='two-sided')
        except Exception: stat_c,p_c=np.nan,np.nan
    else:
        stat_c,p_c=np.nan,np.nan
    rows.append({'task':task,'metric':metric,'n_participants':n,'n_nonzero_diff':int((diff!=0).sum()),'uv1_mean':float(a.mean()),'uv2_mean':float(b.mean()),'mean_diff_uv1_minus_uv2':mean,'ci95_lo':ci_lo,'ci95_hi':ci_hi,
                 'phase3_reported_p':1.0 if task=='cls' else 0.331,
                 'scipy_wilcox_zero_wilcox_p':float(p_a),'scipy_wilcox_zero_wilcox_stat':float(stat_a),
                 'scipy_wilcox_pratt_p':float(p_b),'scipy_wilcox_pratt_stat':float(stat_b),
                 'zeros_dropped_p':float(p_c) if p_c==p_c else np.nan,'zeros_dropped_stat':float(stat_c) if stat_c==stat_c else np.nan,
                 'recommended_method':'Wilcoxon signed-rank, zero_method=wilcox (SciPy default), two-sided; report n_nonzero and tie handling','recommended_p':float(p_a)})

stat_df=pd.DataFrame(rows)
stat_df.to_excel(OUT/'corrected_statistical_comparison.xlsx',index=False)
print(stat_df[['task','phase3_reported_p','scipy_wilcox_zero_wilcox_p','scipy_wilcox_pratt_p','zeros_dropped_p','n_nonzero_diff']].to_string(index=False))
