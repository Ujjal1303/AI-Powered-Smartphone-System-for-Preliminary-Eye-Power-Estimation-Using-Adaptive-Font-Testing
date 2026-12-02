# Phase 5 — Model Selection Report

## Scope
Deployment preparation only. No retraining/tuning/architecture/cutoff changes. No Phase 3/4 modification. No HTML integration performed.

## Candidates (verified Phase 3 nested CV OOF, n=291 eyes, 149 participants, 5-fold participant-grouped)
| Role | Model | Key metrics (fold mean±SD) | Rationale |
|---|---|---:|---|
| Primary regression | **UV2** | MAE 0.6114±0.0835 D, RMSE 0.9789±0.1693, R² 0.7770±0.0431, within±0.50D 0.6735±0.0883 | Lowest observed mean MAE; best within±0.50D among models. |
| Primary classification | **Random Forest** | F1 0.9378±0.0241, Acc 0.9175±0.0334, ROC-AUC 0.9732±0.0125, PR-AUC 0.9865±0.0061, Brier 0.0634±0.0152 | Highest observed mean F1; strong balanced performance. |
| Classification comparator/alt | **UV2** | F1 0.9362±0.0255, Acc 0.9175±0.0334, ROC-AUC 0.9791±0.0088, PR-AUC 0.9900±0.0038, Brier 0.0610±0.0179 | Highest observed mean ROC-AUC/PR-AUC; small margins vs RF. |
| Comparison | **UV1** | Reg MAE 0.6305±0.0923; Cls F1 0.9358±0.0250, ROC-AUC 0.9759±0.0094 | Preserved as comparison model. |

## Statistical caution
UV1 vs UV2 differences are **not statistically significant** (Reg MAE diff 0.01656, 95% CI [-0.03566,0.06710], p=0.126; Cls Acc diff 0.0000, CI [-0.03029,0.03356], p=0.976, tie-handling documented). Do not claim superiority.

## Separate regression/classification rationale
- Regression predicts continuous sphere (D) for magnitude/severity; classification predicts Myopia vs Normal at locked -0.50 D cutoff for screening flag. Different targets, losses, and error costs.
- Best observed regressor (UV2) and best observed classifier by F1 (RF) are different model families; selecting separately preserves observed task-specific performance.
- Deployment should return both outputs with clear labels and uncertainty/limitations; classification threshold/cutoff remains -0.50 D.

## Deployment selection
- `reg_primary`: UV2 (fold artifacts copied)
- `cls_primary`: Random Forest (fold artifacts copied)
- `cls_secondary`: UV2 (copied for comparison/optional)
- `comparison`: UV1 reg/cls (copied)

## Limitations
Nested CV OOF only; 149 participants/291 eyes; no external/prospective/clinical validation. 45 same-participant left/right identical feature-sphere pairs documented in Phase 4.1; not deleted.
