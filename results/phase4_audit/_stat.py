import warnings, json
from pathlib import Path
import numpy as np, pandas as pd
warnings.filterwarnings("ignore")
from scipy.stats import wilcoxon
ROOT=Path.cwd(); P3=ROOT/'results/phase3_full_run1'; P4=ROOT/'results/phase4_audit'
pred=pd.read_csv(P3/'predictions/outer_test_predictions_all.csv')

def boot_ci(vals,n=2000,seed=42,alpha=0.05):
    rng=np.random.default_rng(seed); vals=np.asarray(vals,float); vals=vals[np.isfinite(vals)]
    if len(vals)==0: return np.nan,np.nan,np.nan
    boots=[np.mean(rng.choice(vals,size=len(vals),replace=True)) for _ in range(n)]
    return float(np.mean(vals)), float(np.quantile(boots,alpha/2)), float(np.quantile(boots,1-alpha/2))

rows=[]
details={}
for task in ['reg','cls']:
    tdf=pred[pred.task==task]
    u1=tdf[tdf.model=='UV1'].copy(); u2=tdf[tdf.model=='UV2'].copy()
    # participant-level aggregation
    if task=='reg':
        p1=u1.groupby('participant_id').apply(lambda g: np.mean(np.abs(g.y_pred-g.y_true))).rename('UV1')
        p2=u2.groupby('participant_id').apply(lambda g: np.mean(np.abs(g.y_pred-g.y_true))).rename('UV2')
        metric='MAE'
    else:
        p1=u1.groupby('participant_id').apply(lambda g: np.mean(g.y_pred==g.y_true)).rename('UV1')
        p2=u2.groupby('participant_id').apply(lambda g: np.mean(g.y_pred==g.y_true)).rename('UV2')
        metric='Accuracy'
    merged=pd.concat([p1,p2],axis=1).dropna()
    diff=merged['UV1']-merged['UV2']
    mean,lo,hi=boot_ci(diff.values)
    try:
        stat,pv=wilcoxon(merged['UV1'],merged['UV2'],zero_method='wilcox',correction=False,alternative='two-sided')
    except Exception as e:
        stat,pv=np.nan,np.nan
    # effect size: rank-biserial r = Z/sqrt(N) approximation? compute from wilcoxon: r = 1 - (2*W)/(n*(n+1)/?) Better use common formula r = z/sqrt(n)
    n=len(merged)
    try:
        # normal approx z
        from scipy.stats import norm
        W=stat
        mu=n*(n+1)/4
        sigma=np.sqrt(n*(n+1)*(2*n+1)/24)
        z=(W-mu)/sigma if sigma>0 else np.nan
        r_rb=z/np.sqrt(n) if n>0 else np.nan
    except Exception:
        z=np.nan; r_rb=np.nan
    cohend=float(np.mean(diff)/(np.std(diff,ddof=1)+1e-12))
    rows.append({'task':task,'metric':metric,'n_participants':n,'uv1_mean':float(merged.UV1.mean()),'uv2_mean':float(merged.UV2.mean()),'mean_diff_uv1_minus_uv2':mean,'ci95_lo':lo,'ci95_hi':hi,'wilcoxon_stat':float(stat),'wilcoxon_p':float(pv),'cohens_d_paired':cohend,'rank_biserial_approx':float(r_rb) if r_rb==r_rb else np.nan})
    merged.reset_index().to_csv(P4/'statistical_audit'/f'paired_{task}_participant.csv',index=False)
    details[task]={'n':n,'diff_nonzero':int((diff!=0).sum())}

pd.DataFrame(rows).to_csv(P4/'statistical_audit'/'uv1_uv2_statistical_reanalysis.csv',index=False)
with pd.ExcelWriter(P4/'statistical_audit'/'uv1_uv2_statistical_reanalysis.xlsx') as w:
    pd.DataFrame(rows).to_excel(w,'summary',index=False)
    for task in ['reg','cls']:
        pd.read_csv(P4/'statistical_audit'/f'paired_{task}_participant.csv').to_excel(w,f'paired_{task}',index=False)
(Path(P4/'statistical_audit'/'details.json')).write_text(json.dumps(details,indent=2),encoding='utf-8')
print(pd.DataFrame(rows).to_string(index=False))
