# CIRCUIT — Industrial Pilot Acceptance Criteria

**Audit date:** 2026-12-28/29
**Status:** CRITERIA PROPOSED — no pilot executed; no measured results.

## Mandatory safety/security/legal gates (all must pass)

1. Zero confirmed cross-tenant data exposures; DB RLS runtime verification PASS with non-owner role and FORCE RLS.
2. Independent penetration test completed; no unresolved CRITICAL/HIGH findings without written risk acceptance.
3. Legal/privacy approvals and participant agreements in place; DPIA completed where required.
4. Staging acceptance passed; backup/restore (including encrypted/offsite) drill passed.
5. No SEV1 incidents during pilot; all SEV2 incidents resolved or accepted with documented mitigation.
6. Audit logs available for pilot actions; access reviews completed.

## Functional acceptance criteria (proposed measurable targets)

| Area | Criterion | Target | Measurement |
|---|---|---|---|
| Onboarding/auth | Participants register, login, refresh, manage org/users | 100% of pilot orgs onboarded; no auth blocker defects | Account records + issue log |
| Document management | Upload, scan (clean/infected), extract, review, evidence access | 100% uploads scanned; 0 infected files processed; >=95% of valid test docs accepted | Malware scan records, upload logs |
| Extraction quality | Extracted properties vs ground truth for agreed documents | >=90% field-level precision/recall on agreed material fields (or documented target agreed with participants) | Manual ground-truth comparison |
| Material profiles/observations | Create/verify/compare/variability calculations | >=95% workflows complete without defect; 0 data-integrity errors | Product telemetry/issue log |
| Listings/matching | Publish supply/demand, deterministic match results valid | >=95% listing actions succeed; 100% ineligible matches excluded | Test cases + audit |
| Commercial/fulfilment | Quote/order/shipment/custody/dispute flows on controlled test transaction | 100% controlled transactions complete with intact hash chain | Transaction records |
| Async processing | Upload→worker completion, retries, no lost jobs | >=99.5% jobs complete; dead-letter reviewed daily; 0 lost docs | Queue metrics |
| Performance | Core API latency under pilot load | p95 < 500 ms for standard read/write API at agreed pilot load; readiness < 200 ms; no errors >1% | Staging/pilot metrics |
| Availability | Uptime during pilot window | >=99.5% (excl. planned maintenance) | Monitoring |
| Backup/restore | Daily backups + one full restore drill | 100% backup success; restore verified with data checks | Backup logs + drill report |
| ML (experimental) | Transparent labeling; human review | 100% ML outputs labeled experimental; no automated consequential decisions; 0 fabricated predictions | UI/audit review |
| User satisfaction | Participant feedback | >=80% agree workflows useful; critical usability issues triaged | Survey/interviews |

## Data quality criteria (pilot dataset)

- Minimum dataset agreed pre-pilot (e.g., >=3 material streams, >=50 verified observations with provenance, >=10 listings/demand records, >=5 completed/controlled transactions).
- Missingness/duplicates/unit consistency reported; comparability rules applied and reviewed.
- Ground-truth sample independently reviewed for extraction accuracy.

## Exit/stop criteria

Stop or pause pilot if:
- Any confirmed cross-tenant data leakage or security breach.
- Legal/privacy violation or participant withdrawal for data concerns.
- Data corruption/loss or unrecoverable backup.
- Repeated SEV1/SEV2 incidents or unsafe system behavior.

## Decision outputs

- Go: all mandatory gates passed + all functional targets met or deviations formally accepted.
- Conditional go: minor gaps with dated remediation plan and monitoring, approved by steering group.
- No-go: any mandatory gate failed or critical target missed.

## Current status

No pilot has been executed; no metrics exist. `INDUSTRIAL_PILOT_RESULTS.md` records BLOCKED/not performed.
