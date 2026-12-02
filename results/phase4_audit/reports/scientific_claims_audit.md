# Scientific Claims Audit

## Verdict: **PASS WITH MINOR ISSUES**

## Claim checks
| Claim | Status | Evidence |
|---|---|---|
| UV2 lowest observed mean regression MAE | VERIFIED | UV2 MAE 0.6114±0.0835 D; next UV1 0.6305±0.0923 D. |
| RF highest mean classification F1 | VERIFIED (tie-sensitive) | RF F1 0.9378±0.0241; UV1 0.9358, UV2 0.9362. RF highest by small margin. |
| UV2 highest mean ROC-AUC | VERIFIED | UV2 0.9791±0.0088; UV1 0.9759; RF 0.9732. Small margins, overlapping SDs. |
| UV1 vs UV2 statistically significant | NOT SUPPORTED | Reg MAE diff 0.0166, 95% CI [-0.0357,0.0671], p=0.126; Cls Acc diff 0.0000, CI [-0.0303,0.0336], p≈0.976. |
| Regression acceptable for intended research application | PRELIMINARY | ~67% within ±0.50D, ~44% within ±0.25D for best model; depends on application threshold. Not clinical-grade claim. |
| Classification justifies internal predictive-performance claims | VERIFIED WITH LIMITS | Nested CV OOF only; no external/clinical validation. |
| Small cohort limits generalizability | VERIFIED | 149 participants / 291 eyes, single dataset; requires external prospective validation. |

## Unsupported/avoid
- No clinical diagnostic claims, no external validation claims, no superiority claim for UV2 over UV1.
