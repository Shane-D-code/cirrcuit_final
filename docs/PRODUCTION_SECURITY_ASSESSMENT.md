# CIRCUIT — Production Security Assessment

**Audit date:** 2026-12-28/29
**Verdict: FAIL for production** — multiple critical/high security gates are open. This is an internal engineering assessment, not an independent penetration test.

## Controls verified locally

| Control | Evidence | Result |
|---|---|---|
| Password hashing / no plaintext storage | `test_auth_hardening.py` (`test_login_no_plaintext_stored`, `test_refresh_token_stored_as_hash_not_plaintext`) | PASS |
| Password policy >=12 chars with lower/upper/digit; forbid extra fields; atomic registration; concurrent duplicate handling | `test_auth_hardening.py` | PASS |
| JWT signing/expiry from env config; access token claims; refresh cookie HttpOnly/SameSite | `test_auth_hardening.py` (`test_jwt_signing_and_expiry_use_environment_config`, `test_access_token_claims`, `test_refresh_cookie_configuration`, `test_refresh_cookie_is_httponly_and_samesite`) | PASS |
| Refresh rotation and reuse detection / family revocation; logout clears cookie and denies protected access | `test_auth_hardening.py` | PASS |
| Error responses do not leak credentials/tokens/passwords | `test_auth_hardening.py` | PASS |
| CORS preflight/allowed origin | `test_auth_hardening.py` | PASS |
| Rate limiting (register/login/refresh/API) | code + tests; env-relaxed in test/perf only | PASS code-level |
| CSRF token endpoint/cookie flows | auth routes/tests | PASS code-level |
| RBAC and application tenant scoping | `test_rbac_complete.py`, tenant isolation suites | PASS application-level |
| Malware scanning fail-closed + quarantine + ClamAV EICAR | `test_malware_scanning.py` (7 passed incl. real EICAR with ClamAV 1.5.5) | PASS local |
| Secret scan of tracked files | custom scan of 917 tracked files: 0 private keys/tokens/AWS/JWT/API keys; no tracked `.env`/pem/key files | PASS (limited to regex patterns, not full gitleaks) |
| Backend dependency audit | `pip-audit -r requirements.txt` | **FAIL**: pillow 13.0.0 `CVE-2026-137940`, no fix |
| Frontend production dependency audit | `npm audit --omit=dev` | PASS: 0 vulnerabilities |
| Frontend dev dependencies | `npm audit` | FAIL: 5 dev vulns (vitest/tinypool critical/high, jsdom/parse5) |
| Production config guard | `backend/app/core/config.py` requires `MALWARE_SCAN_ENABLED=true` in production | PASS code-level |
| CI security gate | `ci.yml`: strict `pip-audit`, strict `npm audit --omit=dev`; no `|| true` | Patched; not yet run on Actions |

## Critical / high findings

1. **Database-level RLS fails (CRITICAL)** — 73 public tables lack RLS; cross-tenant `material_profiles` read demonstrated by non-owner role under org-A context; 0 FORCE RLS; runtime role is superuser. See `RLS_RUNTIME_VERIFICATION.md`.
2. **Pillow CVE-2026-137940 unfixed (HIGH)** — no patched version available at audit time in pip-audit; image/document processing attack surface must be assessed.
3. **Independent penetration test absent (HIGH/BLOCKED)** — Docker unavailable and no engagement; see `PENETRATION_TEST_FINDINGS.md`.
4. **Staging/production infrastructure unverified (HIGH)** — no TLS/WAF/secrets manager/least-privilege cloud IAM validation.
5. **Dev toolchain advisories (MEDIUM)** — Tinypool RCE/PP and jsdom advisories affect test tooling only, but CI/dev supply chain should be upgraded.

## Previously fixed in this audit

- Upgraded direct backend deps: `pillow>=13.0,<14.0` (was 12.3.0 with 56 advisories) and `cryptography>=51.0,<52.0` (installed 51.0.1). Residual list reduced from 56 vulnerabilities to 1 unfixable Pillow CVE.
- Upgraded frontend `zod` to `^4.6.7` and `@hookform/resolvers` to `^7.0.37`, clearing the prior high zod advisory; prod audit now 0.
- Implemented fail-closed malware scanning pipeline with scan records and quarantine (migration 0040).
- Rewrote backup/restore scripts to fix credential parsing/error handling and refuse unsafe DB drops.
- Removed `|| true` from CI audits and removed fake-success deployment jobs.

## Legal/compliance

No legal approval, DPIA, DPA, terms/privacy sign-off, or regulatory certification was available. No production or real-customer data should be processed.

## Verdict

**Security gate: FAIL.** Production approval requires closing RLS/superuser, resolving/accepting Pillow CVE with compensating controls, completing independent pentest, staging security validation, and legal sign-off.
