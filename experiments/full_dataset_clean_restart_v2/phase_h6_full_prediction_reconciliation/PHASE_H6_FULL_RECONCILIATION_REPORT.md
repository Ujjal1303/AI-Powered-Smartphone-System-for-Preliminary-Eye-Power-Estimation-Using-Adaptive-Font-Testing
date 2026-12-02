# PHASE H6 — Full Prediction Reconciliation & Model Evaluation

Generated: 2026-11-29T05:08:14
Status: COMPLETE (read-only evaluation; no retraining/promotion/deployment)

## Integrity
- Baseline: 21645 protected files. Changed: 0. Missing: 0. No protected files changed: True.
- Raw files accounted: 958 (566 Myopia + 392 Normal) per protected raw baseline; no dataset modification.

## Reconciliation
- Canonical records: 291 (149 participants). PID 320 OD remains unresolved (no fabricated reference/prediction).
- Phase D prediction rows: 2910 (50 fold models x 291 slots). OK 2782, REJECTED 118, ERROR 0, SKIPPED 10 (PID320 OD unresolved).
- Rejections are valid schema/non-finite/missing-fellow-eye cases; no hidden exclusion.

## Regression (pooled OOF over OK; fold mean±SD in CSV)
Top by MAE:
                       model_id  n      MAE     RMSE       R2    MedAE  within_0.50D
                  fold5_reg_UV1 48 0.658311 1.113004 0.639360 0.166979      0.666667
                fold4_reg_Ridge 59 0.673931 0.957776 0.793112 0.446904      0.576271
                  fold3_reg_UV1 52 0.694502 1.137035 0.558830 0.419298      0.519231
                  fold1_reg_UV1 54 0.699434 1.236816 0.417047 0.323131      0.574074
         fold4_reg_XGBRegressor 59 0.719892 0.961799 0.791370 0.505250      0.474576
                  fold4_reg_UV1 54 0.750087 1.054162 0.652296 0.449551      0.537037
fold2_reg_RandomForestRegressor 59 0.816531 1.335805 0.299588 0.524167      0.474576
                  fold3_reg_UV2 49 0.870204 1.264277 0.395201 0.527413      0.489796

## Classification (pooled OOF over OK; fold mean±SD in CSV)
Top by F1/AUC:
                        model_id  n  Accuracy       F1  ROC_AUC   PR_AUC    Brier
fold5_cls_RandomForestClassifier 56  0.928571 0.944444 0.990476 0.994547 0.045082
         fold5_cls_XGBClassifier 56  0.928571 0.944444 0.982313 0.988620 0.050330
    fold5_cls_LogisticRegression 56  0.928571 0.942857 0.971429 0.979018 0.061656
    fold4_cls_LogisticRegression 59  0.915254 0.933333 0.990789 0.995956 0.068215
         fold4_cls_XGBClassifier 59  0.915254 0.933333 0.975000 0.988864 0.087443
fold1_cls_RandomForestClassifier 58  0.913793 0.929577 0.959211 0.981708 0.078405
fold2_cls_RandomForestClassifier 59  0.915254 0.927536 0.970238 0.982169 0.068507
         fold2_cls_XGBClassifier 59  0.915254 0.927536 0.965476 0.972856 0.066129

## Phase 3 vs Phase D
Paired on identical pid/eye/outer fold where Phase 3 family exists (UV1/UV2/RF cls). See `phase3_vs_phaseD_comparison.csv`, `statistical_comparison.csv`. 5-fold OOF; participant clustering not fully modeled; no superiority claim.

## Selection
- Strongest technically compatible for future isolated HTML staging: **Phase D UV2 via H3.2 adapter** (H4/H5 passed, 31-feature contract fixed, 5-fold, fallback, no fabricated uncertainty). 
- Blockers: no promotion approval; Phase F PASS WITH LIMITATIONS; PID320 OD unresolved; no external/prospective clinical validation; no robust superiority claim.

STOP after H6. No H7/production deployment.
