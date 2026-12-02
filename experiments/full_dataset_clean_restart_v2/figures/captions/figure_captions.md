# Phase E Figure Captions

Generated: 2026-11-29T01:45:54

> Frozen disclosures: canonical OOF coverage 290/291 per model-task; PID 320 OD (raw token "nomal") unresolved/excluded; no fabricated prediction/reference sphere. 5-fold common-test CV (n=5 folds) — do not over-interpret small differences. No external clinical validation. 958 raw files != 958 independent participants.

Figure 1. Raw-to-model data flow and eligibility. Models: N/A. Sample: 958 raw; 941 reg; 933 cls; 17 not supervised; 290/291 canonical OOF. Evaluation: Descriptive frozen Phase D counts. Limitations: Canonical OOF coverage 290/291 per model-task; PID 320 OD (raw "nomal") unresolved/excluded; no fabricated prediction/reference sphere. 958 raw files are not 958 independent participants.

Figure 2. Original raw file composition by source folder. Models: N/A. Sample: 958 raw CSV files. Evaluation: Descriptive counts from full_958_file_inventory.csv. Limitations: Source folder != final supervised label after parsing/eligibility. 958 raw files are not 958 independent participants.

Figure 3. Reference sphere distribution in regression-eligible population. Models: N/A. Sample: 941 regression-eligible records. Evaluation: Histogram with frozen cutoff -0.50 D. Limitations: Canonical OOF coverage 290/291 per model-task; PID 320 OD (raw "nomal") unresolved/excluded; no fabricated prediction/reference sphere. 958 raw files are not 958 independent participants.

Figure 4. UV1 verified architecture. Models: UV1. Sample: N/A (architecture diagram). Evaluation: Derived from src/uv_model.py class/experts/views structure. Limitations: Diagram is code-structure summary; exact hyperparameters in Table 11/config artifacts. Not a deployment claim.

Figure 5. UV2 verified architecture with fellow-eye integration. Models: UV2. Sample: N/A (architecture diagram). Evaluation: Derived from src/uv_model_v2.py HybridUV2 fields. Limitations: Code-structure summary; exact fitted parameters in artifacts. Fellow-eye availability depends on record pairing.

Figure 6. Validation workflow and leakage controls. Models: All evaluated models. Sample: 291 canonical test rows; 941/933 eligible populations. Evaluation: PRIMARY-anchored common-test 5-fold CV with leakage exclusions. Limitations: Canonical OOF coverage 290/291 per model-task; PID 320 OD (raw "nomal") unresolved/excluded; no fabricated prediction/reference sphere. PRIMARY-anchored 5-fold common-test CV; fold mean±SD (n=5) not over-interpreted; no external clinical validation.

Figure 7. Actual vs predicted sphere for regression models. Models: UV1, UV2, Ridge, RandomForestRegressor, XGBRegressor. Sample: 290 canonical OOF records per model. Evaluation: Pooled canonical OOF scatter by model; identity line. Limitations: Canonical OOF coverage 290/291 per model-task; PID 320 OD (raw "nomal") unresolved/excluded; no fabricated prediction/reference sphere. PRIMARY-anchored 5-fold common-test CV; fold mean±SD (n=5) not over-interpreted; no external clinical validation.

Figure 8. Residual distributions for regression models. Models: UV1, UV2, Ridge, RandomForestRegressor, XGBRegressor. Sample: 290 canonical OOF records per model. Evaluation: Pooled OOF residual histograms. Limitations: Canonical OOF coverage 290/291 per model-task; PID 320 OD (raw "nomal") unresolved/excluded; no fabricated prediction/reference sphere. PRIMARY-anchored 5-fold common-test CV; fold mean±SD (n=5) not over-interpreted; no external clinical validation.

Figure 9. Regression performance comparison across models. Models: UV1, UV2, Ridge, RandomForestRegressor, XGBRegressor. Sample: 5 folds; 290 canonical OOF records per fold-set. Evaluation: Fold mean±SD from regression_metrics.csv. Limitations: PRIMARY-anchored 5-fold common-test CV; fold mean±SD (n=5) not over-interpreted; no external clinical validation. Small differences should not be over-interpreted.

Figure 10. Within-diopter accuracy for regression models. Models: UV1, UV2, Ridge, RandomForestRegressor, XGBRegressor. Sample: 290 canonical OOF records per model. Evaluation: Pooled OOF proportion with |error| <= 0.25/0.50/1.00 D. Limitations: Canonical OOF coverage 290/291 per model-task; PID 320 OD (raw "nomal") unresolved/excluded; no fabricated prediction/reference sphere. PRIMARY-anchored 5-fold common-test CV; fold mean±SD (n=5) not over-interpreted; no external clinical validation.

Figure 11. Classification confusion matrices. Models: RandomForestClassifier, XGBClassifier, LogisticRegression, UV1, UV2. Sample: 290 canonical OOF records per model. Evaluation: Pooled OOF confusion matrices at frozen threshold rule; labels 0=Normal,1=Myopia. Limitations: Canonical OOF coverage 290/291 per model-task; PID 320 OD (raw "nomal") unresolved/excluded; no fabricated prediction/reference sphere. Frozen cutoff: Myopia sphere <= -0.50 D.

Figure 12. ROC curves for classification models. Models: RandomForestClassifier, XGBClassifier, LogisticRegression, UV1, UV2. Sample: 290 canonical OOF records per model. Evaluation: Pooled OOF ROC using y_prob. Limitations: Canonical OOF coverage 290/291 per model-task; PID 320 OD (raw "nomal") unresolved/excluded; no fabricated prediction/reference sphere. Pooled OOF AUC; not fold mean±SD.

Figure 13. Precision-recall curves for classification models. Models: RandomForestClassifier, XGBClassifier, LogisticRegression, UV1, UV2. Sample: 290 canonical OOF records per model. Evaluation: Pooled OOF PR using y_prob. Limitations: Canonical OOF coverage 290/291 per model-task; PID 320 OD (raw "nomal") unresolved/excluded; no fabricated prediction/reference sphere. Pooled OOF AP; prevalence shown.

Figure 14. Calibration plots for classification models. Models: RandomForestClassifier, XGBClassifier, LogisticRegression, UV1, UV2. Sample: 290 canonical OOF records per model. Evaluation: Pooled OOF quantile-binned calibration curves. Limitations: Canonical OOF coverage 290/291 per model-task; PID 320 OD (raw "nomal") unresolved/excluded; no fabricated prediction/reference sphere. Binning can be unstable with n=290; interpret cautiously.

Figure 15. RandomForestClassifier feature importance (top 20). Models: RandomForestClassifier fold models. Sample: 5 fold models; top 20 features. Evaluation: Mean±SD of Gini importances across available fold RF classifier models. Limitations: Only RF classifier fold importances verified/extractable; UV1/UV2 expert importances not uniformly exposed as a single stable vector. Importances are model-internal, not causal.

Figure 16. Prediction error analysis. Models: UV1, UV2 and classification models. Sample: 290 canonical OOF records per model-task. Evaluation: Pooled OOF error stratification, FP/FN, extreme residuals. Limitations: Canonical OOF coverage 290/291 per model-task; PID 320 OD (raw "nomal") unresolved/excluded; no fabricated prediction/reference sphere. Extreme residuals may reflect measurement/outlier issues; not automatically bad data.

Figure 17. PRIMARY vs expanded clean-restart model comparison. Models: UV1/UV2/Ridge/RF/XGB/LogReg/RFCls as available. Sample: 290 common held-out test records per model-task; 5 folds. Evaluation: Fold-mean comparison on identical PRIMARY-anchored common test. Limitations: PRIMARY-anchored 5-fold common-test CV; fold mean±SD (n=5) not over-interpreted; no external clinical validation. Small/inconsistent differences do not support superiority claim.

Figure 18. OD vs OS reference and predictions. Models: UV1, UV2. Sample: 141 paired eye records per model (from canonical OOF). Evaluation: Paired by pid_norm+fold+model; only records with both eyes present. Limitations: Canonical OOF coverage 290/291 per model-task; PID 320 OD (raw "nomal") unresolved/excluded; no fabricated prediction/reference sphere. Pairing uses canonical OOF keys; not all participants contribute both eyes in OOF.

