# Chapter 3 — Research Methodology

## 3.1 Overview
The methodology follows a traceable raw-to-model pipeline: raw CSV inventory, parsing/eligibility, leakage-safe grouped validation, model training, OOF prediction generation, independent audit, and reporting. The frozen cutoff for myopia is sphere <= -0.50 D D.

## 3.2 Dataset and Eligibility
- Original raw files: 958 CSVs (566 myopia folder, 392 normal folder).
- Supervised regression eligible: 941 records.
- Supervised classification eligible: 933 records.
- Missing/unparseable supervised targets: 17 records (retained in inventory; no fabrication).
- The 958 files do not represent 958 independent participants.

## 3.3 Data Quality and Unresolved Cases
PID 320 right eye has raw token "nomal" and remains unresolved. It is excluded from supervised canonical OOF and no 0.0 D value is fabricated. The pipeline preserves conflicting-measurement/provenance limitations and does not silently delete records.

## 3.4 Feature Engineering
Features include near/far visual acuity response behaviour, response-time/statistical summaries, age, and engineered eye-level features used by UV1/UV2 and baselines. Feature construction must be interpreted with the participant-aware validation design to avoid leakage.

## 3.5 Models
### 3.5.1 UV1
UV1 is the hybrid univariate/stacked eye-level regression/classification architecture used in prior phases and retained in clean restart evaluation.

### 3.5.2 UV2
UV2 extends UV1 with fellow-eye/context integration where available. Fellow-eye use is a modelling feature, not evidence of clinical diagnosis.

### 3.5.3 Baselines
Regression baselines: Ridge, Random Forest Regressor, XGBoost Regressor. Classification baselines: Logistic Regression, Random Forest Classifier, XGBoost Classifier.

## 3.6 Validation Protocol
- PRIMARY-anchored 5 outer folds (original Phase 3 fold identities preserved).
- Common held-out test observations across compared models.
- Expanded training excludes records touching test PID, measurement-group, or measurement-hash leakage groups.
- No unauthorized undersampling: XGBoost subsample=1.0, RandomForest bootstrap=False, no row deletion/sampling.
- Canonical OOF coverage: 290/291 per model-task; 2900 total OOF rows.

## 3.7 Evaluation Metrics
Regression: MAE, RMSE, R2, Median AE, within +/-0.25/0.50/1.00 D. Classification: Accuracy, Sensitivity, Specificity, Precision, F1, ROC-AUC, PR-AUC, Brier score. Report fold mean +/- SD (n=5) and clearly label pooled OOF where used.

## 3.8 Reproducibility and Audit
Phase D produced manifests, fold assignments, OOF predictions, metrics, and model artifacts. Phase F independently verified checkpoints, recalculated metrics, audited OOF coverage, and assessed leakage risks. Decision: PASS WITH LIMITATIONS.
