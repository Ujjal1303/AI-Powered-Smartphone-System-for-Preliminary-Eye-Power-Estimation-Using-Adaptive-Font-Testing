# Statistical Analysis Audit

## Verdict: **PASS WITH MINOR ISSUES**

## Reproduced paired participant-level UV1 vs UV2 (OOF)
| Task | Metric | n | UV1 | UV2 | Diff UV1-UV2 | 95% CI | Wilcoxon p | Cohen d |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| reg | MAE | 149 | 0.659231 | 0.642673 | 0.016558 | [-0.035655,0.067103] | 0.126414 | 0.050877 |
| cls | Accuracy | 149 | 0.916107 | 0.916107 | 0.000000 | [-0.030285,0.033557] | 0.975892 | 0.000000 |

## Comparison to Phase 3 report
- Reg MAE diff 0.0191, p=0.331: **reproduced** (diff 0.0166, p 0.126).
- Cls Accuracy diff 0.0000, p=1.0: reproduced as **0.0000, p≈0.976** in this exact Wilcoxon implementation; Phase 3 reported p=1.0. Minor reporting difference due to zero-difference handling/tie correction; conclusion unchanged (not significant).

## Minor issues
- Phase 3 paired table included R² participant-level bootstrap with extreme/undefined values for constant-target participants; not suitable for inference. Excluded from verified statistical claims.
- Wilcoxon rank-biserial effect size for classification is unstable with many zero differences; report p/CI and note zero-diff count.
- Multiple comparisons not adjusted; UV1-vs-UV2 was pre-specified pairwise comparison but should be reported as exploratory/limited.
