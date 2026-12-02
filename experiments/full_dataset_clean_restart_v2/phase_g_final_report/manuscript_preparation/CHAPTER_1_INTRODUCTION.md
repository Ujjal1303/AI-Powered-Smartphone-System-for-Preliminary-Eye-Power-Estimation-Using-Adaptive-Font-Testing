# Chapter 1 — Introduction

## 1.1 Introduction
Refractive error is a major cause of avoidable visual impairment. Myopia, or short-sightedness, causes distant objects to appear blurred when uncorrected. VisionScreen is a browser-based research prototype designed to estimate refractive spherical power from monocular near- and far-distance visual-acuity behavioural responses. The system is intended for screening and research evaluation, not for clinical diagnosis.

This revised manuscript integrates the Phase D clean full-dataset restart and the Phase F independent audit. It preserves the original six-chapter DIU FYDP structure while updating scientific claims to match audited evidence.

## 1.2 Motivation
Conventional refraction requires clinical equipment and trained personnel. A browser-based screening workflow may improve accessibility for preliminary screening, but digital acuity behaviour is not equivalent to comprehensive clinical refraction. The project therefore evaluates whether structured behavioural responses, age, and eye-specific features can estimate spherical refractive power under leakage-controlled validation.

## 1.3 Problem Statement
Can a browser-based monocular near/far visual-response workflow, combined with machine-learning models, provide reliable eye-specific spherical refractive power estimation and myopia screening under rigorous participant-aware validation, while preserving scientific transparency about data limitations?

## 1.4 Objectives
- Prepare and audit the complete raw dataset (958 files) with traceable eligibility rules.
- Build leakage-safe supervised regression and classification populations (941 regression-eligible, 933 classification-eligible).
- Evaluate UV1, UV2, and baseline models using PRIMARY-anchored five-fold common-test validation.
- Report audited performance with mandatory limitations and no clinical-diagnosis claims.
- Preserve reproducibility artifacts, manifests, and audit trails.

## 1.5 Scope
In scope: browser-based behavioural data collection, eye-level spherical power estimation, myopia classification at <= -0.50 D, grouped cross-validation, and audited reporting. Out of scope: cylinder/astigmatism estimation, physical eye-disease diagnosis, prospective/external clinical validation, and production clinical deployment.

## 1.6 Contributions
- Full-dataset audit and clean-restart training pipeline with manifest-verified no-undersampling policy.
- UV1/UV2 and baseline evaluation on identical common held-out test observations.
- Phase F independent audit confirming frozen checkpoints and metric recalculation consistency, with explicit limitations.
- Transparent reporting of unresolved evidence, including PID 320 OD and 290/291 OOF coverage.

## 1.7 Organization of the Report
Chapter 2 reviews related work. Chapter 3 describes methodology and validation. Chapter 4 documents system implementation. Chapter 5 presents audited results and discussion. Chapter 6 concludes with limitations and future work.
