# Chapter 6 — Conclusion and Future Work

## 6.1 Conclusion
This study evaluated VisionScreen, a browser-based research prototype for spherical refractive power estimation and myopia screening. The clean full-dataset restart used 958 raw files with 941 regression-eligible and 933 classification-eligible records, under a leakage-controlled PRIMARY-anchored five-fold protocol with no unauthorized undersampling. Audited results show UV1 MAE 0.8454 +/- 0.0707 D and Random Forest classification accuracy 90.70% (F1 0.9272), among other baseline comparisons. Phase F independent audit found no checked metric mismatches and no confirmed static participant-fold leakage, but assigned PASS WITH LIMITATIONS.

## 6.2 Limitations
- 958 raw files are not 958 independent participants.
- PID 320 OD remains unresolved; canonical OOF coverage is 290/291.
- 17 missing/unparseable supervised targets excluded from supervised training.
- Five outer folds provide limited fold-level variability (n=5).
- No prospective or external clinical validation.
- No physical eye-disease diagnosis; no cylinder/astigmatism estimation.
- Expanded models do not demonstrate robust superiority over PRIMARY.
- Residual process risks (fold-internal preprocessing/fellow-eye boundaries) were not re-executed; human figure visual proofing pending.

## 6.3 Future Work
- Obtain prospective, ethically approved clinical validation with standardized refraction protocols.
- Resolve PID 320 OD only through verified evidence; if approved, run versioned correction/retraining.
- Perform external multi-site validation and device/browser calibration studies.
- Investigate cylinder/astigmatism and broader refractive components as separate validated targets.
- Conduct human visual proofing and accessibility/usability evaluation of report figures and interface.
