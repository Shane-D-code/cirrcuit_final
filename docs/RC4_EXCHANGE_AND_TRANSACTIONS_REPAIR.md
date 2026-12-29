# RC4 Exchange and transactions repair

## Result

**PARTIALLY_VERIFIED.** The reported supply listing `422` was reproduced with the form's blank default values: the API correctly required facility, profile, concept, quantity, availability date and location. A stale React state read caused the form to submit anyway after setting validation errors. Supply and demand forms now validate a local `nextErrors` object before mutation and render backend field errors through the shared API error parser.

During a browser check from the earlier RC4 session, an empty supply form showed the six required-field messages and sent zero `POST` requests. That verifies client-side prevention only. It does not verify a valid listing, matching, quotation or transaction journey.

## Workflow matrix

| Workflow | Source contract | Status |
|---|---|---|
| Supply create/update/status | Listing API create, patch and status actions | PARTIALLY_VERIFIED; invalid submit repaired, valid persisted flow not run |
| Demand create/update/status | Demand listing API create/patch/status actions | PARTIALLY_VERIFIED; required client validation repaired |
| Search and deterministic matching | `/api/v1/matches` and listing search routes | PARTIALLY_VERIFIED; no actual compatible candidates were passed through browser |
| Quote requests/offers | `/api/v1/quotes` route family | BLOCKED pending valid listing journey |
| Orders | `/api/v1/orders` route family | BLOCKED pending quote acceptance and persisted reload |
| Shipments, logistics, delivery receipt | `/api/v1/fulfilment` route family | BLOCKED pending real order and receipt journey |

Matching eligibility/ranking must be described as deterministic unless a trained model is demonstrably used. No candidate match or prediction was invented. Backend validation remains in place.

## Changed files and verification

- `frontend/src/features/listings/CreateSupplyListingPage.tsx`
- `frontend/src/features/listings/CreateDemandListingPage.tsx`

`npm run lint`, `npm run typecheck` and `npm run build` passed. The full frontend test suite had **53 passed and 2 failed**; one failure reports missing mocked ingestion service methods in a document page test and the other is an app navigation expectation in the already modified `App.test.tsx`. The full backend suite passed **629 passed, 4 skipped**. No database migration was made.

## Remaining proof

Valid listing creation/publish, evidence attachment, cross-tenant visibility, generated compatible match, quote negotiation, order creation, shipment updates and receipt confirmation need a browser E2E run against an available browser runtime and isolated development data.
