# Prioritized Remediation Plan (H8.1.2)

## Scope
- Read-only audit only. No installs/upgrades/downgrades performed.
- All 87 installed packages queried via OSV; 90 advisory IDs detailed.

## Findings summary
- Severity (OSV-reported): {'MODERATE': 28, 'HIGH': 28, 'UNKNOWN': 25, 'CRITICAL': 5, 'LOW': 4}
- Packages with advisories: {'pillow': 62, 'filelock': 17, 'keras': 7, 'protobuf': 2, 'scikit-learn': 2}

## Priority order
1. **CRITICAL/HIGH (OSV-reported)**: keras, pillow, protobuf, scikit-learn, filelock - confirm actual affected version ranges and code paths in VisionScreen/H8 runtime.
2. **Model/runtime-sensitive deps**: tensorflow/keras/sklearn/joblib/xgboost/catboost/numpy/scipy/protobuf - any fix must be tested for model load and prediction parity (Phase 3 + UV2 H3.2, -0.50D, 31-feature schema).
3. **Web/runtime deps**: flask/werkzeug/waitress/jinja2 - test auth, CSRF, CORS, rate limiting, session, safe errors.
4. **Locking/reproducibility**: create pinned lock after verified upgrades; re-scan transitive graph.

## Required before remediation
- Separate explicit approval for isolated test environment/package changes.
- Full regression: H8 security tests + H4/H5/H6 compatibility/parity checks.
- No production deployment.
