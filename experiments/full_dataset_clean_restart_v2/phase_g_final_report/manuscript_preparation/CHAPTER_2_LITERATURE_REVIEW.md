# Chapter 2 — Literature Review

## 2.1 Introduction
This chapter reviews smartphone/browser-based vision screening, refractive error estimation, machine-learning approaches, and validation pitfalls relevant to VisionScreen. The existing 25-reference bibliography is preserved; citation consistency is checked separately.

## 2.2 Smartphone and Web-Based Vision Screening
Prior work has explored digital visual acuity and refractive screening using mobile or web interfaces. These studies show feasibility under controlled conditions but also highlight calibration, distance, illumination, and device variability constraints. VisionScreen extends this line by using monocular near/far behavioural response features rather than claiming clinical refraction equivalence.

## 2.3 Machine Learning for Refractive Error Estimation
Regression and classification models have been used for refractive error estimation and myopia screening. Common risks include data leakage, participant-level dependence, inflated performance from improper splits, and unclear reporting of thresholds. VisionScreen addresses these through participant-aware grouped validation, frozen cutoff, and independent audit.

## 2.4 Validation and Leakage Control
Bilateral eye correlation and repeated measurements can leak information across train/test splits. The clean-restart protocol uses PRIMARY-anchored five-fold common-test validation and excludes test PID/measurement-group/hash leakage groups from training. Static Phase F checks found no participant-fold overlap or OOF-fold mismatch; however, fold-internal preprocessing/fellow-eye boundary re-execution remains a residual process risk.

## 2.5 Gap Analysis
Existing systems often lack transparent raw-to-model lineage, unresolved-case handling, or independent audit. VisionScreen contributes an audited pipeline with explicit disclosures: 958 raw files are not 958 independent participants; 290/291 canonical OOF coverage; PID 320 OD unresolved; no external clinical validation.

## 2.6 Summary
The literature supports cautious exploration of digital screening tools but does not justify clinical-diagnosis claims from behavioural models alone. VisionScreen is positioned as a research prototype with audited internal validation.
