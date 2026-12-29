# CIRCUIT Backup and Recovery

**Phase:** 12 — Deployment and Production Operations  
**Status:** PROCEDURE DOCUMENTED — restore test NOT yet performed

**Rule:** "A backup that has never been restored is not a verified backup." This restore test has **not** been performed.

---

## 1. What to back up

| Component | What | Method |
|---|---|---|
| PostgreSQL database | Full schema + data (including `alembic_version`) | `pg_dump` / logical backup |
| PostGIS | Included in database backup | — |
| Document storage | Stored originals + generated reports | Filesystem copy / snapshot of `DOCUMENT_STORAGE_PATH` |
| Application config | `backend/.env`, `frontend/.env` (git-ignored) | Secure configuration store (never commit secrets) |

## 2. Database backup

```
pg_dump -h localhost -p 5432 -U circuit_user circuit > circuit_$(date +%F).sql
```

Use `pg_dump` with `--schema=public` or a full-cluster backup as appropriate. Verify the dump completes without errors.

## 3. Document storage backup

Copy the storage root:
```
cp -r storage /backup/storage_$(date +%F)
```
or take a filesystem snapshot.

## 4. Restore procedure (not yet tested)

1. Provision a fresh PostgreSQL 18 + PostGIS 3.7 instance.
2. Create the `circuit` database and `circuit_user`.
3. Restore the database: `psql -U circuit_user -d circuit < circuit_YYYY-MM-DD.sql`.
4. Run `alembic upgrade head` to confirm schema is at head.
5. Restore the document storage root to `DOCUMENT_STORAGE_PATH`.
6. Restore `backend/.env` and `frontend/.env` from secure configuration store.
7. Start the backend and frontend.
8. Run smoke test: login, upload, download, assessment, report generation.
9. Verify cross-tenant isolation still holds.

## 5. Migration and rollback

- Review migration SQL before applying to production.
- Test upgrade and downgrade on a copy of production data.
- Never apply an unreviewed destructive migration to production.
- Rollback = redeploy previous build + revert migrations (reviewed).

## 6. Data retention and deletion

- Document soft-delete retains stored bytes; archive retains bytes.
- No automated data-retention policy implemented (documented gap).
- Physical deletion of documents requires explicit purge; not exposed via API by default.

## 7. Verification status

| Item | Status |
|---|---|
| Backup procedure documented | Documented |
| Restore procedure documented | Documented |
| Restore test performed | NOT PERFORMED |
| Backup of secrets tested | NOT PERFORMED |
