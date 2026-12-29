# CIRCUIT RC3 — India Legal and Regulatory Readiness

**Status:** BLOCKED — external legal-readiness assessment completed only as a structured gap analysis; no independent qualified legal review has been performed; no written legal approval obtained.
**Assessment date:** 2026-12-29.
**Rule applied:** This document is not a legal opinion and does not constitute statutory approval. No applicable legal requirements are invented. All regulatory items must be verified against current official sources (Gazette of India, MoEFCC, CPCB, BIS, etc.) by a qualified legal reviewer. The legal approval gate is BLOCKED until an independent qualified legal reviewer provides written approval.

## Scope and limitations

CIRCUIT operates in India as a multi-material industrial waste exchange and resource intelligence platform. This assessment covers the regulatory areas relevant to industrial waste/material exchange, data protection, contracts, evidence authenticity, platform liability, and AI-prediction misrepresentation risk. It does **not** cover sector-specific permits that only a facility-level operator can hold.

Items marked `VERIFICATION_PENDING` have not been confirmed against an official gazette/source in this environment (CPCB site unreachable; MoEFCC specific notification URLs not located; DPDPC site unreachable). They must be verified by the legal reviewer.

## Regulatory readiness matrix

| # | Regulatory area | Rule / notification (identifier to be verified) | Publication date (to be verified) | Effective date (to be verified) | Amendments (to be verified) | Applicable material/industry | Applicability conditions | Responsible party | Evidence required | CIRCUIT workflow implications | Legal uncertainty | External legal review required |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Environment (Protection) Act | Environment (Protection) Act, 1986 | VERIFICATION_PENDING | VERIFICATION_PENDING | Multiple amendments | All industrial materials/waste | Any industrial activity discharging/handling waste | Occupier/operator | Consent, authorisation, records | Platform must not imply it grants environmental authorisation | HIGH | YES |
| 2 | Hazardous and Other Wastes Rules | Hazardous and Other Wastes (Management and Transboundary Movement) Rules, 2016 | VERIFICATION_PENDING | VERIFICATION_PENDING | Amended 2022, 2023 | Hazardous waste (e.g., certain slags, red mud, chemical residues) | Handling/storage/transport of hazardous waste | Occupier/occupier’s authorised transporter | Authorisation, manifest, records | Platform must distinguish hazardous vs non-hazardous; must not facilitate un authorised hazardous-waste movement | HIGH | YES |
| 3 | Solid Waste Management Rules | Solid Waste Management Rules, 2016 | VERIFICATION_PENDING | VERIFICATION_PENDING | Amended | Municipal/solid waste | ULBs, waste generators | Urban local body / generator | Segregation, delivery to authorised processor | Relevance to C&D and organic fractions | MEDIUM | YES |
| 4 | C&D Waste Management Rules | Construction and Demolition Waste Management Rules, 2016 | VERIFICATION_PENDING | VERIFICATION_PENDING | — | C&D waste, recycled aggregates | C&D waste generators, processing facilities | Waste generator / processing agency | Authorisation, utilisation plan | Listings of recycled aggregate need evidence of authorised processing | MEDIUM | YES |
| 5 | Plastic Waste Management Rules | Plastic Waste Management Rules, 2016 | VERIFICATION_PENDING | VERIFICATION_PENDING | Amended 2018, 2021, 2022 | Recycled plastics, plastic waste | Producers, importers, brand owners, processors | PIBO / processor | Registration, EPR compliance | Recycled-plastic listings must not imply EPR compliance by platform | MEDIUM | YES |
| 6 | E-Waste Management Rules | E-Waste (Management) Rules, 2022 | VERIFICATION_PENDING | VERIFICATION_PENDING | — | E-waste | Manufacturers, producers, refurbishers, recyclers | Producer / recycler | Authorisation, e-waste manifest | Not currently a listed CIRCUIT material category; flag if added | MEDIUM | YES |
| 7 | Fly ash utilisation notifications | MoEFCC fly ash utilisation notification (S.O. series, 1999 as amended) | VERIFICATION_PENDING | VERIFICATION_PENDING | Amended 2003, 2009, 2016, 2021 | Fly ash (power generation) | Coal/lignite thermal power plants | Power plant, cement/ash users | Ash utilisation report, MoU | Platform must not bypass ash-allocation/auction/statutory obligations | HIGH | YES |
| 8 | CPCB directions/guidelines | CPCB guidelines/directions (various) | VERIFICATION_PENDING | VERIFICATION_PENDING | Various | Multiple | Industry-specific | Industry / SPCB | Consent, compliance reports | CPCB site unreachable in this env; source URLs not located | HIGH | YES |
| 9 | SPCB consent & authorisation | Consent to Establish (CTE), Consent to Operate (CTO), authorisation under HazWaste Rules | VERIFICATION_PENDING | VERIFICATION_PENDING | Varies by state | Facility-specific | Facility setup/operation | Facility operator | CTE, CTO, authorisation | Supplier verification must not substitute for SPCB consent | HIGH | YES |
| 10 | BIS standards | BIS standards (material-specific) | VERIFICATION_PENDING | VERIFICATION_PENDING | Varies | Materials where BIS specifies | Use of standards-marked material | Manufacturer/user | BIS certification/licence | Standards not redistributed; platform references only | MEDIUM | YES |
| 11 | Transportation & storage | Motor Vehicles Act, HazWaste Rules manifest, state storage norms | VERIFICATION_PENDING | VERIFICATION_PENDING | Varies | Hazardous/industrial waste transport | Transporter | Transporter | Permit, manifest, GPS tracking | Transporter verification must not substitute for transport permit | HIGH | YES |
| 12 | Data protection & privacy | Digital Personal Data Protection Act, 2023 | VERIFICATION_PENDING | VERIFICATION_PENDING | — | Personal data of users/orgs | Any processing of personal data | Data fiduciary (platform) | Consent, notice, breach handling | User/org data must not be used for ML training without authorisation | HIGH | YES |
| 13 | Contractual responsibility | Contract Act, platform TOS, supplier/buyer/transporter agreements | VERIFICATION_PENDING | VERIFICATION_PENDING | — | All transactions | Platform users | Supplier/buyer/transporter | Contract, PO, invoice, CoA | Platform must allocate responsibility; not a party to sale | MEDIUM | YES |
| 14 | Evidence authenticity & retention | IT Act, sector rules, limitation periods | VERIFICATION_PENDING | VERIFICATION_PENDING | — | Uploaded evidence/documents | Platform users | Supplier (uploader) | CoA, lab reports, hash, timestamps | Document hash, audit trail, retention policy | MEDIUM | YES |
| 15 | Platform liability & limitations | Contract/TOS, safe harbour considerations | VERIFICATION_PENDING | VERIFICATION_PENDING | — | Platform operations | Platform | Platform | TOS, limitation-of-liability | Platform must not certify waste/materials | HIGH | YES |
| 16 | AI prediction misrepresentation risk | Consumer protection, DPDP Act, sector rules | VERIFICATION_PENDING | VERIFICATION_PENDING | — | ML predictions/quality scores | Platform users | Platform | Prediction provenance, human review | Predictions must never certify/comply/approve | HIGH | YES |

## Key legal distinctions the platform must preserve

CIRCUIT must never treat these as interchangeable:

1. **Material suitability** (engineering fit for an end use) ≠ **Regulatory applicability** (whether a rule applies) ≠ **Regulatory compliance** (whether the rule is met) ≠ **Environmental authorisation** (CTE/CTO/hazardous-waste authorisation held by a facility) ≠ **Supplier verification** (platform's identity/evidence check) ≠ **Product certification** (BIS/third-party certification) ≠ **Buyer acceptance** (commercial acceptance by buyer).

2. The platform must not claim to certify waste or materials.

3. The exchange workflow must not bypass ash allocation, auction, or other applicable statutory obligations (notably fly ash obligations on thermal power plants).

4. Ambiguous and indeterminate regulatory cases must be flagged for human review, not auto-resolved by the platform.

5. ML predictions must never certify material, approve statutory compliance, override deterministic rules, automatically approve suppliers, guarantee transactions, or invent missing measurements (see RC3_REAL_WORLD_ML_VALIDATION.md).

## Public research data and commercial listings

Public research data imported into CIRCUIT must not be represented as material available for purchase, and must not become a commercial listing or verified supplier evidence (see Workstream B5). No production customer data may be used for model training without explicit authorisation and legal/privacy controls.

## Legal approval gate

| Gate | Required condition | Status |
|---|---|---|
| Independent qualified legal review | Written approval from a qualified legal reviewer confirming regulatory coverage and platform controls | BLOCKED — no legal reviewer engaged; no written approval obtained |

## Next actions

1. Engage a qualified Indian legal/regulatory reviewer.
2. Verify every rule/notification identifier, publication date, effective date, and amendment against the Gazette of India / MoEFCC / CPCB / BIS / SPCB official sources.
3. Confirm CPCB fly ash utilisation, hazardous-waste, and SPCB consent requirements applicable to each material category.
4. Confirm DPDP Act 2023 obligations for user/organisation data and ML training.
5. Update this register with verified citations and page references.
6. Obtain written legal approval before marking the legal gate PASS.
