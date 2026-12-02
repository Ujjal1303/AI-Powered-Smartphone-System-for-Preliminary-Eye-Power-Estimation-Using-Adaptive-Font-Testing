# Chapter 4 — System Implementation

## 4.1 System Overview
The implemented system includes data processing scripts, model training/evaluation pipelines, artifact generation, and a browser-based VisionScreen interface prototype. This chapter documents implemented components only and distinguishes them from proposed improvements.

## 4.2 Data Processing Pipeline
Raw CSV files are inventoried and parsed into structured records. Eligibility rules determine supervised regression/classification membership. Missing/unparseable supervised targets are retained in inventory and excluded from supervised training without fabrication. PID 320 OD remains unresolved.

## 4.3 Model Training and Evaluation Implementation
The Phase D clean restart runs fixed configurations with leakage controls and no unauthorized undersampling. Outputs include fold assignments, OOF predictions, fold metrics, aggregate metrics, comparison tables, manifests, and saved models. Phase E generated figures/tables from frozen outputs only.

## 4.4 Software Architecture
The repository contains Python training/evaluation code, processed datasets, experiment artifacts, and integrated application assets. The HTML v3 interface is an existing prototype; this manuscript phase does not modify HTML v3.

## 4.5 Deployment and Testing Evidence
Deployment/inference evidence is limited to repository artifacts and previously documented tests. No prospective or external clinical validation has been completed. Tier-2 replay records, where referenced in historical evidence, must not be described as clinical validation.

## 4.6 Implementation Limitations
The system estimates spherical power only and does not diagnose eye diseases. It does not estimate cylinder/astigmatism. Performance is based on internal grouped cross-validation with 290/291 canonical OOF coverage and unresolved data-quality cases.
