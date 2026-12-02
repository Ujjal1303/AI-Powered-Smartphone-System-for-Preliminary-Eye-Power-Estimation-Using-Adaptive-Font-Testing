# PHASE H8.1 — Dependency Vulnerability & Security Deep Audit

Generated: 2026-11-29T05:24:40
Type: READ-ONLY. No packages installed/upgraded/removed. No production exposure.

## Baseline / Integrity
- Baseline captured before audit. Final integrity report written at end of H8.1.

## Dependency/CVE
- Python 3.10.11; 87 installed packages. `pip check`: PASS (no broken requirements).
- H8 requirements unpinned/minimal (`requirements.txt` has 9 direct entries).
- OSV batch scan queried 18 key packages via api.osv.dev; **pip-audit/safety NOT installed**. Scan is **partial**, not full transitive coverage.
- OSV findings recorded in `cve_vulnerability_scan.csv` (includes keras/protobuf/scikit-learn findings as returned by OSV). Verify exploitability and compatible fixed versions before remediation.

## Application Security (H8 staging)
- Controls present: auth, PBKDF2, CSRF, rate limit, CORS allowlist, size limit, safe errors, security headers.
- Gaps: env auth/test bypass flags, in-memory rate limit, secret fallback, no lockout/audit, user hash file in app dir, static localhost CORS. See `application_security_findings.csv`.

## Model/Runtime Compatibility
- UV2/Phase 3 artifacts present; H3.2 contract present; schema/cutoff/fallback preserved by prior evidence. Dependency upgrades for CVEs carry model serialization/runtime risk; test before changes.

## Decisions
- Dependency security: **NO_GO_FOR_PRODUCTION**
- CVE exposure: **MEDIUM_TO_HIGH_PARTIAL_SCAN**
- Application security: **CONDITIONAL_STAGING_ONLY**
- Privacy readiness: **PARTIAL**
- Model runtime compatibility: **PASS_WITH_DEPENDENCY_RISK**
- Staging readiness: **CONDITIONAL_GO**
- Production security readiness: **NO_GO**

STOP after H8.1. No remediation/H9 without separate explicit approval.
