# CIRCUIT — Production Integration Verification

**Audit date:** 2026-12-28/29
**Status:** PARTIAL / BLOCKED for live external providers. Internal dependencies (DB, PostGIS, Redis) verified locally; external email/object-storage/OCR integrations are stub or unconfigured.

## Integration inventory

| Integration | Configuration | Live status | Verification | Status |
|---|---|---|---|---|
| PostgreSQL + PostGIS | `DATABASE_URL` SQLAlchemy/psycopg; local PostgreSQL 18.7, PostGIS 3.7.1 | Local live | `/health/ready` returned database ok, postgis enabled 3.7.1; migration + backup tests | PASS local |
| Redis | Local Redis; queue depth queried via `QueueClient` | Local live | `/health/ready` returned queue depths; worker not active | PARTIAL |
| ClamAV malware scanner | `clamav_binary=clamscan`, `CLAMAV_TEST_DB` signatures; installed ClamAV 1.5.5 | Local live | Real EICAR detection test PASS | PASS local; signature update automation missing |
| Email notifications | `NOTIFICATION_EMAIL_PROVIDER` default `stub`; options `stub`/`smtp`/`ses`; `StubEmailProvider` logs messages | Stub only | No SMTP/SES credentials; provider fallback logs unconfigured | BLOCKED / STUB |
| Object storage | `STORAGE_BACKEND=local` default; `s3` option | Local filesystem only | No S3/MinIO credentials; S3 path unverified | BLOCKED / LOCAL |
| OCR / document extraction | Local extraction libraries (PyMuPDF etc.); no live paid OCR provider configured | Local | Extraction test suites pass | PARTIAL local |
| External identity/SSO | Not configured / not present in tested scope | N/A | Not implemented/verified | NOT IMPLEMENTED |
| Payment / settlement gateway | No external gateway configured; commercial orders/fulfilment are platform records | N/A | Tests cover internal state transitions only | NOT IMPLEMENTED |
| Mapping tiles | Frontend maplibre bundle; no external tile provider credentials verified | Build only | No live map tile fetch test | UNVERIFIED |
| Monitoring/APM | Structured logs observed (JSON log lines); no external APM/Sentry/metrics backend verified | Local logs only | uvicorn log shows `circuit.http` request logs | PARTIAL |

## Constraints

- No live external credentials were available; activating real email/SMS/storage/OCR/payment would require explicit authorization and secrets management.
- Docker unavailable, so containerized network integration (API↔Redis↔worker↔DB↔object storage) was not tested.
- Readiness reports queue depth from shared local Redis; production should isolate Redis/namespaces and verify worker heartbeat.

## Risk

- HIGH: Production email/notification flows cannot be relied on with stub provider; password reset/invitation emails were not live-tested.
- HIGH: Local disk storage is not production-safe for multi-instance deployment/durability.
- MEDIUM: No external monitoring/alerting/backup offsite integration verified.

## Next action

Configure staging with real managed Postgres/PostGIS, Redis, S3-compatible storage, SMTP/SES sandbox, malware scanner sidecar with signature updates, and observability; run contract and failure-injection tests; document provider SLAs/secrets rotation.
