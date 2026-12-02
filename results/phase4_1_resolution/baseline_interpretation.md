# Baseline Classifier Interpretation

## Baseline_majority (classification)
- Definition: predicts the majority training-class label; in this dataset/fold behavior it produced constant positive (Myopia) predictions with probability 1.0 on outer-test OOF.
- N eyes: 291 (149 participants, 291 eyes). Positive class: Myopia (sphere <= -0.50 D).
- Prevalence (actual myopia): 0.6529 (190/291).
- Confusion matrix [[TN,FP],[FN,TP]]: [[0, 101], [0, 190]]
- Sensitivity/Recall = TP/(TP+FN) = 190/190 = 1.0000
- Specificity = TN/(TN+FP) = 0/101 = 0.0000

## Why sensitivity is 1.0 and specificity is 0.0
The classifier predicts every eye as Myopia (positive). Therefore all actual myopia cases are detected (TP=190, FN=0, sensitivity=1.0), but no actual normal cases are correctly rejected (TN=0, FP=101, specificity=0.0). This is a trivial constant-positive behavior, not discriminative performance.

## PR-AUC context
- Reported PR-AUC = 0.6529.
- For a constant-score classifier, sklearn average_precision_score equals the positive-class prevalence (here ~0.6529). This can appear deceptively moderate/high but does **not** indicate useful discrimination. ROC-AUC is 0.5, which correctly reflects no discrimination.
- Reporting rule: always present Baseline_majority with prevalence, confusion matrix, specificity=0, ROC-AUC=0.5, and a note that PR-AUC reflects prevalence for constant predictions.

## Implication
Model comparisons should not interpret Baseline_majority sensitivity/PR-AUC as competitive performance. Use it only as a trivial lower-bound reference.
