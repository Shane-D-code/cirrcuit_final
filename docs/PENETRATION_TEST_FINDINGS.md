# CIRCUIT — Penetration Test Findings

**Audit date:** 2026-12-28/29
**Independent penetration test status: NOT PERFORMED / BLOCKED.**
Reason: no independent tester/engagement available; Docker daemon unavailable; no staging deployment exposed for testing. This document records internal security verification findings only and must not be represented as an independent pentest.

## Independent test status

| Item | Status |
|---|---|
| Scope/authorization | Not established |
| Independent tester | Not engaged |
| Staging target | Not deployed (BLOCKED) |
| External network/TLS tests | Not possible |
| Report | Not produced |

## Internal findings (not independent pentest)

| ID | Severity | Finding | Evidence | Status |
|---|---|---|---|---|
| INT-01 | CRITICAL | Cross-tenant read possible because `material_profiles` (and 72 other public tables) lack RLS; non-owner role with org-A tenant context saw org-A and org-B rows | `rls-runtime-evidence.json`; `RLS_RUNTIME_VERIFICATION.md` | OPEN |
| INT-02 | CRITICAL | Application connects as PostgreSQL superuser (`circuit_user`), bypassing RLS and granting excessive privileges | `pg_roles` check (`rolsuper=t`) | OPEN |
| INT-03 | HIGH | Pillow 13.0.0 `CVE-2026-137940` has no fixed version; document/image parsing dependency is reachable via ingestion | `pip-audit-strict.txt` | OPEN / upstream dependent |
| INT-04 | HIGH | Production deployment/staging security controls (TLS, WAF, secrets manager, non-root container runtime, network policies) unverified | No infrastructure; Docker unavailable | BLOCKED |
| INT-05 | MEDIUM | Dev-dependency critical/high advisories in vitest/tinypool/jsdom/parse5 | `npm-audit-full.txt` | OPEN (dev only) |
| INT-06 | HIGH | 0 tables FORCE RLS; even enabled RLS can be bypassed by table owner | `rls-runtime-evidence.json` | OPEN |
| INT-07 | INFO | Secret scan of 917 tracked files found no hardcoded private keys/tokens/AWS/JWT/API keys; no tracked real `.env` files | custom regex scan | PASS (not a substitute for gitleaks entropy scan) |

## Manual verification performed

- Unauthenticated/authenticated HTTP smoke on real uvicorn (same host): auth/register/login/me endpoints behaved as expected; rate limiting was raised via env for benchmark only.
- Automated security/auth tests: auth hardening, RBAC, tenant isolation application layer, graph security, material security, malware scanning E2E all passed (599 passed/3 skipped full suite).
- ClamAV 1.5.5 real EICAR upload quarantined (test suite).

## Required next steps

1. Close INT-01/INT-02/INT-06 and retest.
2. Provision isolated staging with production-like config and engage an independent penetration tester (web/API/authz/infrastructure/cloud).
3. Provide remediation window and retest evidence before production launch.
