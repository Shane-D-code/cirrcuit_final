# CIRCUIT — Phase 5: Commercial Transaction Lifecycle

Phase 5 turns verified supply/demand matches into an auditable commercial agreement without a
payment gateway. Buyers issue quote requests tied to their listings and match results; sellers
respond with structured, append-only offer revisions; buyers accept one revision to create exactly
one order with frozen commercial terms.

## Modules delivered

| Module | Backend | Frontend (`/commercial/*`) |
|---|---|---|
| A — Quote requests | `quote_requests`, `POST/GET /quotes`, `GET /quotes/inbox`, submit/cancel | Quote Request Inbox, Sent Quote Requests, New Quote Request |
| B — Structured offers | `offer_revisions`, append-only revisions with full price breakdown | Offer Composer with derived total and counteroffer mode |
| C — Negotiation state machine | submit, accept, reject, counteroffer, withdraw, expire; acting user + organisation on every action | Negotiation History with role-aware actions |
| D — Acceptance → order | `orders`, transactional + idempotent creation, frozen snapshots | Accept & Create Order → Order Details |
| E — Order lifecycle | `DRAFT`, `OFFERED`, `ACCEPTED`, `SCHEDULED`, `IN_TRANSIT`, `DELIVERED`, `RECEIVED`, `CLOSED`, `CANCELLED`, `DISPUTED` | Order Dashboard, Order Details, authorised transition controls |
| F — Frontend screens | real API wiring via React Query | Inbox, Sent, Composer, Negotiation History, Offer Comparison, Order Dashboard, Order Details, Commercial Terms, Order Activity Timeline |
| G — Durable notifications | `notification_events`, `notification_deliveries` with retry-safe in-app delivery | Notifications page + Deliver Pending action |
| H — Audit & tamper protection | `order_status_history`, row locks, uniqueness, RLS, frozen snapshot immutability | Read-only presentation of frozen terms and audit history |

## Core invariants

- **Tenant isolation:** all Phase 5 tables carry `organisation_id` and PostgreSQL RLS policies use
  `circuit_current_tenant_org_id()`. Buyers can only act on their own quote requests; only the
  issuing seller organisation can submit, withdraw or revise an offer.
- **One open quote per match pair:** partial unique index on `quote_requests` prevents duplicate
  open requests for the same supply/demand/match pair.
- **One submitted offer per quote:** partial unique index on `offer_revisions` prevents two
  simultaneously `SUBMITTED` offers for a quote request.
- **Append-only revisions:** counteroffers insert a new row with `revision_number + 1` and
  `supersedes_revision_id`; prior revisions become `SUPERSEDED` and are never overwritten.
- **Price consistency:** `total_estimated_price = material_price + freight + handling + taxes −
  supplier_contribution`, enforced in both API schemas and the database.
- **Exactly one order per accepted offer:** `orders.offer_id` is unique; acceptance uses
  `SELECT ... FOR UPDATE` plus idempotency lookup so concurrent or repeated accepts return the same
  order.
- **Frozen snapshots:** `orders` stores `price_breakdown`, quantity, unit, delivery terms, listing
  refs, `material_profile_version`, `assessment_snapshot`, `evidence_references` and
  `compliance_references`. Order transitions never modify these fields.
- **Audit trail:** every transition is authorised and appended to `order_status_history` with the
  acting user and organisation; `quote_requests`, `offer_revisions` and `orders` are also written
  to `audit_events`.
- **No payment gateway:** commercial agreement is established by offer acceptance; no revenue,
  invoicing or payment processing is introduced.

## API endpoints (all under `/api/v1`)

### Quote requests
- `POST /quotes` — create a quote request (buyer, verified orgs, published supply + own demand listing)
- `GET /quotes` — buyer's sent quote requests (paginated, optional `status`)
- `GET /quotes/inbox` — seller's received quote requests (paginated, optional `status`)
- `GET /quotes/{quote_request_id}` — single quote request
- `POST /quotes/{quote_request_id}/submit` — `DRAFT → SUBMITTED`
- `POST /quotes/{quote_request_id}/cancel` — cancel an open request

### Offers & negotiation
- `POST /quotes/{quote_request_id}/offers` — create a `DRAFT` revision (seller)
- `GET /quotes/{quote_request_id}/offers` — all revisions, append-only
- `GET /quotes/{quote_request_id}/offers/{offer_id}` — single revision
- `POST /quotes/{quote_request_id}/offers/{offer_id}/submit` — `DRAFT → SUBMITTED`
- `POST /quotes/{quote_request_id}/offers/{offer_id}/accept` — buyer acceptance; creates one order (optional `idempotency_key`)
- `POST /quotes/{quote_request_id}/offers/{offer_id}/reject` — buyer rejection
- `POST /quotes/{quote_request_id}/offers/{offer_id}/withdraw` — seller withdrawal
- `POST /quotes/{quote_request_id}/offers/{offer_id}/counteroffer` — seller creates next `SUBMITTED` revision

### Orders & notifications
- `GET /orders` — orders for the caller's organisation (optional `role`, `status`)
- `GET /orders/{order_id}` — order with frozen commercial snapshots
- `POST /orders/{order_id}/transition` — `{"to_status": "...", "comment": "..."}`, authorised by party and state
- `GET /orders/{order_id}/history` — full audited transition history
- `GET /notifications` — durable notification events (optional `type`, `status`)
- `POST /notifications/deliver` — retry-safe in-app delivery of pending events

## Migrations & verification

- Schema migration: `backend/alembic/versions/0017_commercial_txn.py` (native PostgreSQL enums,
  check constraints, partial unique indexes, RLS policies).
- Backend tests: `backend/app/tests/test_commercial_transaction.py` (24 tests covering state
  machines, permissions, concurrency/idempotency, frozen terms, order lifecycle, notifications and
  expiry) plus `backend/app/tests/test_migrations.py` schema assertions.
- Frontend tests: `frontend/src/features/commercial/api.service.test.ts` and
  `frontend/src/features/commercial/commercialPages.test.tsx`.

Run verification with:

```bash
cd backend && .venv/bin/pytest -q app/tests/test_commercial_transaction.py app/tests/test_migrations.py
cd backend && .venv/bin/ruff check alembic/versions/0017_commercial_txn.py app/models/quotations.py \
  app/schemas/quotations.py app/repositories/quotation_repository.py \
  app/services/quotation_service.py app/services/order_service.py \
  app/services/notification_service.py app/api/v1/endpoints/quotations.py
cd frontend && npm run lint && npm run typecheck && npm test && npm run build
```
