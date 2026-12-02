# H8.1 Security Remediation Plan (Staging)

## Priority 1 - Requires separate approval before action
- **CVE remediation**: Review `cve_vulnerability_scan.csv`. keras/protobuf/scikit-learn have OSV findings. Do not upgrade blindly; test model serialization/loading and prediction parity in isolated env before any change.
- **Full dependency scan**: Install/run approved scanner (pip-audit/safety) in isolated environment with approval; scan all transitive deps.
- **Secret management**: Move `H8_SECRET_KEY` and bootstrap credentials to secret manager/KMS; remove env/plaintext patterns for production.

## Priority 2 - Staging hardening
- Disable `H8_AUTH_ENABLED`, `H8_TEST_MODE`, `H8_ALLOW_INSECURE_TRANSPORT/COOKIES`, `H8_DEBUG` overrides in production config; enforce via deployment guard.
- Replace in-memory rate limiter with shared backend for multi-worker deployment.
- Add password policy, lockout/backoff, and auth audit logging.
- Move `staging_users.json` outside web root; restrict file permissions; consider encrypted storage.
- Externalize CORS allowlist and security config per environment; no localhost defaults in production.

## Priority 3 - Privacy/ops
- Configure log redaction/retention/access controls; ensure no request bodies/PHI in logs.
- Define backup/restore for any auth/user store; verify TLS cert provisioning and rotation.
- Run penetration/security review before any production exposure.

## Constraints
- No package install/upgrade/removal without explicit approval.
- No model retraining/modification. Validate model compatibility before dependency changes.
- No production deployment without separate explicit approval.
