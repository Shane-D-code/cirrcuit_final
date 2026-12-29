# CIRCUIT RC3 — Industrial Pilot Plan

**Status:** READY_FOR_PARTICIPANT_ONBOARDING (plan prepared; no actual participants confirmed).
**Prepared:** 2026-12-29.
**Rule applied:** No participation or transactions fabricated. Placeholders used where information must be supplied by actual participants. Pilot remains blocked until a genuine supplier and buyer agree to participate. Payments remain outside the platform unless a separately approved scope change is authorised.

## H1 — Pilot design

| Element | Detail |
|---|---|
| Pilot type | Controlled, single-transaction supplier–buyer pilot |
| Material category | To be confirmed by participants (candidate: fly ash, but architecture remains multi-material) |
| Genuine material supplier | PLACEHOLDER — not yet identified |
| Genuine industrial buyer | PLACEHOLDER — not yet identified |
| Real material specifications | PLACEHOLDER — to be supplied by supplier (CoA, lab report) |
| Authentic laboratory evidence | PLACEHOLDER — supplier-uploaded CoA / XRF / leachability report |
| Realistic quantity and availability | PLACEHOLDER — tonnes, to be declared by supplier |
| Documented intended end use | PLACEHOLDER — to be declared by buyer (e.g., cement manufacture, road base) |
| Logistics arrangements | PLACEHOLDER — transporter, route, permit to be confirmed |
| Inspection and acceptance criteria | PLACEHOLDER — to be agreed by supplier and buyer |

## H2 — Pilot onboarding (checklists with placeholders)

### Supplier onboarding checklist
- [ ] Supplier organisation registered on CIRCUIT
- [ ] Organisation verification submitted (verification queue)
- [ ] Organisation verified by platform operator (placeholder: not yet done)
- [ ] Supplier declaration signed (placeholder template)
- [ ] Material registered (name, category, source, process of generation)
- [ ] Authentic laboratory evidence uploaded (CoA, XRF/XRD/ICP, leachability/TCLP, moisture/density, particle size)
- [ ] Data-sharing consent provided
- [ ] Document consent provided (evidence may be reviewed, not published as commercial listing)
- [ ] Material quality profile built from reviewed extraction
- [ ] Supply listing created (DRAFT → submitted → review → published)
- [ ] Quantity, unit, price, location, availability declared

### Buyer onboarding checklist
- [ ] Buyer organisation registered on CIRCUIT
- [ ] Organisation verification submitted and verified (placeholder: not yet done)
- [ ] Buyer specification declared (material, quality parameters, quantity, price ceiling, location, end use)
- [ ] Demand listing created (DRAFT → submitted → review → published)
- [ ] Buyer reviews supplier evidence and suitability assessment
- [ ] Acceptance/rejection criteria defined

### Shared requirements
- [ ] Material evidence requirements (CoA, lab report, sampling method, date)
- [ ] Document consent (supplier consents to extraction/review; evidence not redistributed as commercial offer)
- [ ] Data-sharing consent (supplier/buyer consent to use data for matching; not for public model training)
- [ ] Supplier declaration (material origin, hazardous/non-hazardous, permits held)
- [ ] Buyer specification (intended end use, quality acceptance)
- [ ] Material inspection process (pre-delivery sampling, third-party option)
- [ ] Logistics responsibility matrix (who arranges transport, permits, insurance)
- [ ] Quotation template (placeholder)
- [ ] Purchase-order workflow (placeholder)
- [ ] Delivery and acceptance workflow (placeholder)
- [ ] Dispute and rejection workflow (placeholder)

### Consent and data rules (placeholders)
- Supplier declaration: PLACEHOLDER TEXT — to be signed by supplier
- Buyer specification: PLACEHOLDER TEXT — to be signed by buyer
- Data-sharing consent: PLACEHOLDER TEXT — no customer data used for model training without authorisation
- Public research data must not be represented as material available for purchase

## H3 — Pilot transaction (end-to-end test plan)

| Step | Action | Owner | Status | Evidence placeholder |
|---|---|---|---|---|
| 1 | Supplier registers material | Supplier | NOT STARTED | Registration record |
| 2 | Supplier uploads authentic evidence | Supplier | NOT STARTED | Document upload + malware scan + extraction |
| 3 | CIRCUIT processes evidence | Platform | NOT STARTED | Processing events, extraction result |
| 4 | Supplier reviews extracted values | Supplier | NOT STARTED | Evidence review sign-off |
| 5 | Buyer submits demand | Buyer | NOT STARTED | Demand listing |
| 6 | CIRCUIT identifies candidates | Platform | NOT STARTED | Match results |
| 7 | Buyer reviews evidence and suitability | Buyer | NOT STARTED | Review record |
| 8 | Supplier and buyer exchange quotation | Both | NOT STARTED | Quote request + offer (off-platform agreement) |
| 9 | Both parties agree commercial terms | Both | NOT STARTED | Contract off-platform |
| 10 | Transaction executed outside/inside platform per contractual design | Both | NOT STARTED | PO / invoice (off-platform unless scope approved) |
| 11 | Logistics arranged | Transporter | NOT STARTED | Transporter profile, permit, rate card |
| 12 | Dispatch and custody recorded | Supplier/transporter | NOT STARTED | Shipment, dispatch, custody events |
| 13 | Delivery and inspection recorded | Buyer | NOT STARTED | Delivery confirmation, load delivery |
| 14 | Buyer acceptance or rejection recorded | Buyer | NOT STARTED | Buyer receipt (confirm/partial/reject) |
| 15 | Transaction evidence retained | Platform | NOT STARTED | Audit trail, report |

Payments remain outside the platform (no payment rails in scope).

## H4 — Pilot KPIs (to be measured once participants confirmed)

- Time to onboard a supplier (registration → verified)
- Time to create a verified listing (listing → published)
- Time to process documents (upload → extraction complete)
- Extraction accuracy (vs gold-standard annotations — requires real PDFs; Workstream C gap)
- Time to find a relevant buyer (demand → match)
- Match relevance (buyer acceptance of candidate)
- Quotation response time (quote → offer)
- Order completion (offer accepted → order)
- Delivery reliability (dispatched → delivered)
- Rejection rate (buyer rejections / total deliveries)
- Evidence completeness (documents with complete extraction review)
- User satisfaction (supplier/buyer survey — placeholder)

## H5 — Pilot acceptance criteria

See `docs/RC3_PILOT_ACCEPTANCE_CRITERIA.md`.

## Pilot status

| Gate | Required condition | Status |
|---|---|---|
| Genuine supplier confirmed | Actual supplier organisation agrees to participate | BLOCKED — no supplier identified |
| Genuine buyer confirmed | Actual buyer organisation agrees to participate | BLOCKED — no buyer identified |
| Real material category & specifications | Supplier provides authentic material specs | BLOCKED |
| Authentic laboratory evidence | Supplier provides real CoA/lab report | BLOCKED |
| Pilot transaction completed | End-to-end steps 1–15 executed with real participants | BLOCKED |
| Payments in scope | Only if separately approved scope change | OUT OF SCOPE (unless approved) |

**Overall pilot status:** BLOCKED / READY_FOR_PARTICIPANT_ONBOARDING until actual external participants agree to participate. No participation or transactions are claimed.
