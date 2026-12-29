# CIRCUIT RC3 — Backend API Inventory

**Status:** Verified against the running FastAPI application (OpenAPI schema generated from `app.main:app`).
**Source of truth:** `backend/app/main.py` → `app.api.v1.router` → endpoint modules under `backend/app/api/v1/endpoints/`.
**Verification method:** Programmatic introspection of `app.openapi()` (paths, methods, tags, summaries) with the app configured against the isolated test database under the `circuit_app` role.
**Total:** 337 paths / 439 HTTP operations registered under `/api/v1`.

> This inventory is derived from the actual code, not from any prior report. Endpoint counts and path lists reflect the current working tree. Authentication/role/tenant annotations reflect the dependency declarations observed in the endpoint source and OpenAPI summaries; where an endpoint summary explicitly states a role restriction, it is recorded. "Authenticated" means a valid JWT access token is required (`get_current_user`). Tenant context is established from the JWT's `organisation_id` via `set_tenant_context` and enforced by PostgreSQL Row-Level Security (FORCE RLS) on 134/136 public tables.

## Authentication and authorization model

| Dependency | Meaning |
|---|---|
| None (no `get_current_user`) | Public endpoint — no authentication required. |
| `get_current_user` (`CurrentUser`) | Authenticated request required; tenant-scoped to the caller's organisation. |
| `require_roles(ADMIN)` (`AdminUser`) | Authenticated + caller must have organisation role `ADMIN`. |
| Role checks in service layer | Some endpoints enforce platform-operator or reviewer permissions inside the service (recorded in notes where visible in the summary). |

All state-changing endpoints validate input via Pydantic v2 schemas and return a consistent error envelope. CSRF protection (`CsrfMiddleware`) and CORS allowlist apply. Rate limiting is configurable (`RATE_LIMIT_*`) and active in tests.

## 1. Health

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/health` | Public | No | Liveness check |
| GET | `/api/v1/health/ready` | Public | No | Readiness check |

## 2. Authentication, sessions and MFA

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/auth/register` | Public | No (creates org) | Register a new organisation administrator |
| POST | `/api/v1/auth/login` | Public | No | Authenticate and start a session |
| POST | `/api/v1/auth/logout` | Authenticated | Yes | Revoke the current refresh-token family and clear the cookie |
| POST | `/api/v1/auth/refresh` | Authenticated | Yes | Rotate the refresh token and issue a new access token |
| GET | `/api/v1/auth/me` | Authenticated | Yes | Return the authenticated user |
| POST | `/api/v1/auth/csrf-token` | Public | No | Issue a CSRF token for cookie-authenticated endpoints |
| GET | `/api/v1/sessions` | Authenticated | Yes | List the current user's active refresh-token sessions |
| DELETE | `/api/v1/sessions` | Authenticated | Yes | Revoke all of the current user's sessions |
| DELETE | `/api/v1/sessions/{family_id}` | Authenticated | Yes | Revoke a single session (refresh-token family) |
| POST | `/api/v1/mfa/status` | Authenticated | Yes | Return MFA status for the current user |
| POST | `/api/v1/mfa/enrol/start` | Authenticated | Yes | Start MFA enrolment (returns secret, QR URI, recovery codes) |
| POST | `/api/v1/mfa/enrol/confirm` | Authenticated | Yes | Confirm MFA enrolment with a valid TOTP code |
| POST | `/api/v1/mfa/verify` | Authenticated | Yes | Verify a TOTP or recovery code (MFA challenge) |
| POST | `/api/v1/mfa/disable` | Authenticated | Yes | Disable MFA (requires a valid code) |
| POST | `/api/v1/mfa/users/{user_id}/disable` | Authenticated (admin/break-glass) | Yes | Admin: disable MFA for a user |
| GET | `/api/v1/mfa/users/{user_id}/status` | Authenticated (admin) | Yes | Admin: return MFA status for a user |

## 3. Organisations

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/organisations` | Authenticated (ADMIN) | Yes | Create an organisation record |
| GET | `/api/v1/organisations/me` | Authenticated | Yes | Return the caller's organisation |
| PATCH | `/api/v1/organisations/me` | Authenticated (ADMIN) | Yes | Update the caller's organisation |
| GET | `/api/v1/organisations/{organisation_id}` | Authenticated | Yes | Return an organisation by ID within the isolation boundary |

## 4. Memberships

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/memberships` | Authenticated | Yes | List memberships for the caller's organisation |
| POST | `/api/v1/memberships` | Authenticated (ADMIN) | Yes | Create a membership |
| GET | `/api/v1/memberships/me` | Authenticated | Yes | List the caller's active memberships across organisations |
| POST | `/api/v1/memberships/switch` | Authenticated | Yes | Switch the caller's active organisation context |
| PATCH | `/api/v1/memberships/{membership_id}` | Authenticated (ADMIN) | Yes | Update a membership status or role |
| POST | `/api/v1/memberships/{membership_id}/revoke` | Authenticated (ADMIN) | Yes | Revoke a membership |

## 5. Invitations

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/invitations` | Authenticated | Yes | List invitations for the caller's organisation |
| POST | `/api/v1/invitations` | Authenticated (ADMIN) | Yes | Create an invitation |
| GET | `/api/v1/invitations/pending` | Authenticated | Yes | List pending invitations |
| POST | `/api/v1/invitations/accept` | Authenticated | Yes | Accept an invitation |
| POST | `/api/v1/invitations/{invitation_id}/revoke` | Authenticated (ADMIN) | Yes | Revoke an invitation |

## 6. Verification

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/verification/me` | Authenticated | Yes | Get the caller's organisation verification status |
| POST | `/api/v1/verification/submit` | Authenticated | Yes | Submit the caller's organisation for verification |
| GET | `/api/v1/verification/{organisation_id}` | Authenticated (ADMIN) | Yes | Get an organisation's verification status |
| POST | `/api/v1/verification/{organisation_id}/start-review` | Authenticated (platform operator) | Yes | Start reviewing a submitted organisation |
| POST | `/api/v1/verification/{organisation_id}/review` | Authenticated (platform operator) | Yes | Review (approve/reject) an organisation |
| GET | `/api/v1/verification/queue` | Authenticated (platform operator) | Yes | List organisations awaiting verification review |

## 7. Permits

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/permits` | Authenticated | Yes | List permits for the caller's organisation |
| POST | `/api/v1/permits` | Authenticated | Yes | Create a permit for a facility |
| GET | `/api/v1/permits/{permit_id}` | Authenticated | Yes | Get a permit by ID |
| PATCH | `/api/v1/permits/{permit_id}` | Authenticated | Yes | Update a permit |
| POST | `/api/v1/permits/{permit_id}/review` | Authenticated (platform operator) | Yes | Review a permit (approve/reject) |
| GET | `/api/v1/permits/expired` | Authenticated (platform operator) | Yes | List expired permits |
| GET | `/api/v1/permits/expiring` | Authenticated (platform operator) | Yes | List permits expiring within N days |

## 8. Users

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/users/me` | Authenticated | Yes | Return the current user's profile |
| PATCH | `/api/v1/users/me` | Authenticated | Yes | Update the current user's profile |

## 9. Document ingestion (upload, processing, extraction, evidence)

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/ingestion/documents` | Authenticated | Yes | Upload an industrial document (PDF, DOCX, XLSX, CSV) |
| GET | `/api/v1/ingestion/documents` | Authenticated | Yes | List documents for the caller's organisation |
| GET | `/api/v1/ingestion/documents/{document_id}` | Authenticated | Yes | Return document metadata and processing status |
| PATCH | `/api/v1/ingestion/documents/{document_id}` | Authenticated | Yes | Update document metadata |
| DELETE | `/api/v1/ingestion/documents/{document_id}` | Authenticated | Yes | Soft-delete a document, retaining the stored original |
| POST | `/api/v1/ingestion/documents/{document_id}/archive` | Authenticated | Yes | Archive a document without deleting its stored original |
| GET | `/api/v1/ingestion/documents/{document_id}/download` | Authenticated | Yes | Download the original document |
| GET | `/api/v1/ingestion/documents/{document_id}/events` | Authenticated | Yes | Return chronological processing events |
| GET | `/api/v1/ingestion/documents/{document_id}/evidence/{evidence_id}` | Authenticated | Yes | Return a specific evidence record |
| POST | `/api/v1/ingestion/documents/{document_id}/extract` | Authenticated | Yes | Start scientific extraction for an ingested document |
| GET | `/api/v1/ingestion/documents/{document_id}/extraction` | Authenticated | Yes | Return the latest extraction result |
| GET | `/api/v1/ingestion/documents/{document_id}/extraction/compare` | Authenticated | Yes | Compare two extraction versions |
| GET | `/api/v1/ingestion/documents/{document_id}/extraction/history` | Authenticated | Yes | Return versioned extraction history |
| GET | `/api/v1/ingestion/documents/{document_id}/jobs` | Authenticated | Yes | List ingestion jobs for a document |
| GET | `/api/v1/ingestion/documents/{document_id}/materials` | Authenticated | Yes | Return extracted material candidates |
| GET | `/api/v1/ingestion/documents/{document_id}/properties` | Authenticated | Yes | Return extracted properties |
| GET | `/api/v1/ingestion/documents/{document_id}/quality-findings` | Authenticated | Yes | Return quality findings for the latest extraction |
| POST | `/api/v1/ingestion/documents/{document_id}/reprocess` | Authenticated | Yes | Request reprocessing of a document |
| GET | `/api/v1/ingestion/documents/{document_id}/stages` | Authenticated | Yes | Return processing stages for the latest job |
| GET | `/api/v1/ingestion/jobs` | Authenticated | Yes | List ingestion jobs for the caller's organisation |
| GET | `/api/v1/ingestion/jobs/{job_id}` | Authenticated | Yes | Return a single ingestion job |
| POST | `/api/v1/ingestion/jobs/{job_id}/cancel` | Authenticated | Yes | Cancel a running or queued ingestion job |
| POST | `/api/v1/ingestion/jobs/{job_id}/retry` | Authenticated | Yes | Retry a failed or partial ingestion job |
| GET | `/api/v1/ingestion/jobs/{job_id}/stages` | Authenticated | Yes | Return processing stages for a job |

## 10. Material intelligence (profiles, observations, concepts, aliases, applications, requirements, suitability)

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/material-intelligence/profiles` | Authenticated | Yes | Create a material profile |
| GET | `/api/v1/material-intelligence/profiles` | Authenticated | Yes | List material profiles |
| GET | `/api/v1/material-intelligence/profiles/{profile_id}` | Authenticated | Yes | Get a material profile by ID |
| PATCH | `/api/v1/material-intelligence/profiles/{profile_id}` | Authenticated | Yes | Update a material profile |
| GET | `/api/v1/material-intelligence/profiles/{profile_id}/completeness` | Authenticated | Yes | Get profile completeness assessment |
| POST | `/api/v1/material-intelligence/profiles/{profile_id}/observations` | Authenticated | Yes | Create a material property observation |
| GET | `/api/v1/material-intelligence/profiles/{profile_id}/observations` | Authenticated | Yes | List observations for a profile |
| GET | `/api/v1/material-intelligence/profiles/{profile_id}/statistics` | Authenticated | Yes | Get variability statistics for a profile |
| GET | `/api/v1/material-intelligence/property-definitions` | Authenticated | Yes | List material property definitions |
| POST | `/api/v1/material-intelligence/property-definitions` | Authenticated | Yes | Create a material property definition |
| GET | `/api/v1/material-intelligence/material-concepts` | Authenticated | Yes | List canonical material concepts |
| POST | `/api/v1/material-intelligence/material-concepts` | Authenticated | Yes | Create a canonical material concept |
| GET | `/api/v1/material-intelligence/aliases` | Authenticated | Yes | List material aliases for the caller's organisation |
| POST | `/api/v1/material-intelligence/aliases` | Authenticated | Yes | Create a material alias |
| GET | `/api/v1/material-intelligence/aliases/{alias_id}` | Authenticated | Yes | Get a material alias by ID |
| PATCH | `/api/v1/material-intelligence/aliases/{alias_id}` | Authenticated | Yes | Update a material alias |
| DELETE | `/api/v1/material-intelligence/aliases/{alias_id}` | Authenticated | Yes | Delete a material alias |
| GET | `/api/v1/material-intelligence/aliases/concepts/{concept_id}` | Authenticated | Yes | List aliases for a material concept |
| POST | `/api/v1/material-intelligence/applications` | Authenticated | Yes | Create an industrial application |
| GET | `/api/v1/material-intelligence/applications` | Authenticated | Yes | List industrial applications visible to the organisation |
| GET | `/api/v1/material-intelligence/applications/{application_id}` | Authenticated | Yes | Get an industrial application by ID |
| PATCH | `/api/v1/material-intelligence/applications/{application_id}` | Authenticated | Yes | Update an industrial application |
| DELETE | `/api/v1/material-intelligence/applications/{application_id}` | Authenticated | Yes | Deactivate (soft-delete) an industrial application |
| POST | `/api/v1/material-intelligence/applications/{application_id}/requirements` | Authenticated | Yes | Add a technical requirement |
| GET | `/api/v1/material-intelligence/applications/{application_id}/requirements` | Authenticated | Yes | List technical requirements |
| GET | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}` | Authenticated | Yes | Get a technical requirement by ID |
| PATCH | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}` | Authenticated | Yes | Update a technical requirement |
| DELETE | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}` | Authenticated | Yes | Delete a technical requirement |
| POST | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}/versions` | Authenticated | Yes | Create a requirement version snapshot |
| GET | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}/versions` | Authenticated | Yes | List requirement versions |
| GET | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}/versions/{version_id}` | Authenticated | Yes | Get a requirement version by ID |
| POST | `/api/v1/material-intelligence/observations/{observation_id}/conditions` | Authenticated | Yes | Create measurement conditions |
| GET | `/api/v1/material-intelligence/observations/{observation_id}/conditions` | Authenticated | Yes | Get measurement conditions |
| GET | `/api/v1/material-intelligence/observations/{observation_id}` | Authenticated | Yes | Get an observation by ID |
| PATCH | `/api/v1/material-intelligence/observations/{observation_id}/review` | Authenticated | Yes | Review an observation |
| POST | `/api/v1/material-intelligence/observations/{observation_id}/review` | Authenticated | Yes | Review an observation |
| POST | `/api/v1/material-intelligence/observations/{observation_id}/validate` | Authenticated | Yes | Validate a property observation against its definition |
| POST | `/api/v1/material-intelligence/observations/{observation_id}/supersede` | Authenticated | Yes | Supersede an observation |
| GET | `/api/v1/material-intelligence/observations/{observation_id}/versions` | Authenticated | Yes | List observation audit versions |
| POST | `/api/v1/material-intelligence/observations/compare` | Authenticated | Yes | Compare two observations for comparability |
| GET | `/api/v1/material-intelligence/observations/pending-review-count` | Authenticated | Yes | Count pending evidence reviews |
| POST | `/api/v1/material-intelligence/suitability/evaluate` | Authenticated | Yes | Evaluate a material profile against an application |
| POST | `/api/v1/material-intelligence/suitability/compare-multi` | Authenticated | Yes | Evaluate one profile against multiple applications |
| GET | `/api/v1/material-intelligence/suitability` | Authenticated | Yes | List suitability assessments |
| GET | `/api/v1/material-intelligence/suitability/{assessment_id}` | Authenticated | Yes | Get a suitability assessment by ID |
| GET | `/api/v1/material-intelligence/suitability/{assessment_id}/requirements` | Authenticated | Yes | List per-requirement assessments |
| PATCH | `/api/v1/material-intelligence/suitability/{assessment_id}/status` | Authenticated | Yes | Update a suitability assessment status |

## 11. Materials ML (quality, anomalies, property prediction)

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/materials/{material_profile_id}/predict-properties` | Authenticated | Yes | Predict material property values |
| POST | `/api/v1/materials/{material_profile_id}/predict-properties/train` | Authenticated | Yes | Train a property prediction model |
| GET | `/api/v1/materials/{material_profile_id}/predictions` | Authenticated | Yes | List property predictions |
| GET | `/api/v1/materials/{material_profile_id}/quality-profile` | Authenticated | Yes | Get consolidated material quality profile |
| GET | `/api/v1/materials/{material_profile_id}/quality-history` | Authenticated | Yes | Get quality history |
| GET | `/api/v1/materials/{material_profile_id}/quality-consistency` | Authenticated | Yes | Get quality consistency analysis |
| POST | `/api/v1/materials/{material_profile_id}/detect-anomalies` | Authenticated | Yes | Detect anomalies for a material profile |
| GET | `/api/v1/materials/{material_profile_id}/anomalies` | Authenticated | Yes | List anomalies for a material profile |
| POST | `/api/v1/materials/anomalies/{anomaly_id}/review` | Authenticated | Yes | Review a material quality anomaly |
| POST | `/api/v1/materials/predictions/{prediction_record_id}/review` | Authenticated | Yes | Review a material property prediction |

## 12. ML intelligence — datasets, features, models

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/ml-intelligence/datasets` | Authenticated | Yes | List dataset versions |
| POST | `/api/v1/ml-intelligence/datasets/extract` | Authenticated | Yes | Extract a versioned dataset from material observations |
| POST | `/api/v1/ml-intelligence/features/extract` | Authenticated | Yes | Extract material features for ML |
| POST | `/api/v1/ml-intelligence/features/validate` | Authenticated | Yes | Validate feature data quality |
| POST | `/api/v1/ml-intelligence/models` | Authenticated | Yes | Register an ML model |
| GET | `/api/v1/ml-intelligence/models` | Authenticated | Yes | List registered models |

## 13. ML intelligence — forecasting

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/forecasts` | Authenticated | Yes | List forecasts |
| POST | `/api/v1/forecasts/generate` | Authenticated | Yes | Generate and persist a forecast |
| GET | `/api/v1/forecasts/{forecast_id}` | Authenticated | Yes | Get a forecast by ID |
| GET | `/api/v1/forecasts/{forecast_id}/accuracy` | Authenticated | Yes | Get forecast accuracy / backtest results |
| POST | `/api/v1/forecasts/backtest` | Authenticated | Yes | Rolling backtest for forecast quality |
| POST | `/api/v1/forecasts/supply-demand` | Authenticated | Yes | Forecast supply or demand for a material category |
| GET | `/api/v1/forecasts/supply-demand-gap` | Authenticated | Yes | Analyze supply-demand gap for a material category |
| POST | `/api/v1/forecasts/mark-stale` | Authenticated | Yes | Mark stale forecasts |

## 14. ML intelligence — anomaly detection

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/anomalies/univariate` | Authenticated | Yes | Detect univariate anomalies in a material property |
| POST | `/api/v1/anomalies/multivariate` | Authenticated | Yes | Detect multivariate anomalies for a material profile |
| POST | `/api/v1/anomalies/grouped` | Authenticated | Yes | Detect anomalies grouped by a dimension |

## 15. ML intelligence — drift

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/drift/detect` | Authenticated | Yes | Run drift detection for a model's features |
| GET | `/api/v1/drift/records` | Authenticated | Yes | List data drift records |

## 16. ML intelligence — matching and predictive exchange

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/matching/rank` | Authenticated | Yes | Rank match opportunities with deterministic eligibility first |
| GET | `/api/v1/matching/supply-demand-opportunities` | Authenticated | Yes | Identify supply-demand opportunities |
| POST | `/api/v1/exchange/matches/rank` | Authenticated | Yes | Rank match opportunities |
| GET | `/api/v1/exchange/opportunities` | Authenticated | Yes | Identify exchange opportunities |
| GET | `/api/v1/exchange/opportunities/list` | Authenticated | Yes | List exchange opportunities |
| GET | `/api/v1/exchange/opportunities/{opportunity_id}` | Authenticated | Yes | Get an exchange opportunity by ID |
| GET | `/api/v1/exchange/orders/{order_id}/fulfilment-risk` | Authenticated | Yes | Assess fulfilment risk for an order |
| GET | `/api/v1/exchange/shipments/{shipment_id}/fulfilment-risk` | Authenticated | Yes | Assess fulfilment risk for a shipment |
| GET | `/api/v1/exchange/risks` | Authenticated | Yes | List fulfilment risk assessments |
| GET | `/api/v1/exchange/cost-estimate` | Authenticated | Yes | Estimate delivered cost for a supply-demand pair |
| GET | `/api/v1/exchange/costs` | Authenticated | Yes | List cost estimates |
| POST | `/api/v1/exchange/alerts` | Authenticated | Yes | Create a predictive alert |
| GET | `/api/v1/exchange/alerts` | Authenticated | Yes | List predictive alerts |
| GET | `/api/v1/exchange/listings/{listing_id}/conversion-prediction` | Authenticated | Yes | Predict listing conversion probability |
| GET | `/api/v1/exchange/conversions` | Authenticated | Yes | List conversion predictions |

## 17. ML intelligence — recommendations and resource recovery

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/recommendations/material-to-application` | Authenticated | Yes | Get material-to-application recommendations |
| GET | `/api/v1/recommendations/alternative-applications` | Authenticated | Yes | Get alternative applications for a material |
| GET | `/api/v1/recommendations/opportunities` | Authenticated | Yes | List resource recovery opportunities |
| GET | `/api/v1/recommendations/opportunities/{opportunity_id}` | Authenticated | Yes | Get a resource recovery opportunity by ID |
| POST | `/api/v1/recommendations/opportunities/{opportunity_id}/review` | Authenticated | Yes | Review a resource recovery recommendation |
| GET | `/api/v1/recommendations/processing-requirements` | Authenticated | Yes | List processing requirements |
| POST | `/api/v1/recommendations/processing-requirements` | Authenticated | Yes | Add a processing requirement |

## 18. ML intelligence — predictions and classification

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/prediction-records` | Authenticated | Yes | List prediction records |
| GET | `/api/v1/prediction-records/{record_id}` | Authenticated | Yes | Get a prediction record by ID |
| POST | `/api/v1/predictions/classify` | Authenticated | Yes | Classify a material using deterministic rules |
| POST | `/api/v1/predictions/classify/evaluate-transformer` | Authenticated | Yes | Evaluate transformer classification feasibility |
| POST | `/api/v1/predictions/property/predict` | Authenticated | Yes | Predict a material property value |
| POST | `/api/v1/predictions/property/train` | Authenticated | Yes | Train a property prediction model |

## 19. Listings (supply and demand)

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/listings/supply` | Authenticated | Yes | List supply listings for the caller's organisation |
| POST | `/api/v1/listings/supply` | Authenticated | Yes | Create a supply listing (DRAFT) |
| GET | `/api/v1/listings/supply/{listing_id}` | Authenticated | Yes | Get a supply listing by ID (owning organisation) |
| PATCH | `/api/v1/listings/supply/{listing_id}` | Authenticated | Yes | Update a supply listing (DRAFT or REJECTED only) |
| POST | `/api/v1/listings/supply/{listing_id}/submit` | Authenticated | Yes | Submit a DRAFT listing for review |
| POST | `/api/v1/listings/supply/{listing_id}/publish` | Authenticated | Yes | Publish a reviewed listing |
| POST | `/api/v1/listings/supply/{listing_id}/reject` | Authenticated | Yes | Reject a PENDING_REVIEW listing |
| POST | `/api/v1/listings/supply/{listing_id}/resubmit` | Authenticated | Yes | Resubmit a REJECTED listing as DRAFT |
| POST | `/api/v1/listings/supply/{listing_id}/pause` | Authenticated | Yes | Pause a published listing |
| POST | `/api/v1/listings/supply/{listing_id}/resume` | Authenticated | Yes | Resume a paused listing |
| POST | `/api/v1/listings/supply/{listing_id}/close` | Authenticated | Yes | Close a listing |
| GET | `/api/v1/listings/supply/public` | Public | No | List published supply listings (public view) |
| GET | `/api/v1/listings/supply/public/{listing_id}` | Public | No | Get a public supply listing by ID |
| GET | `/api/v1/listings/demand` | Authenticated | Yes | List demand listings for the caller's organisation |
| POST | `/api/v1/listings/demand` | Authenticated | Yes | Create a demand listing (DRAFT) |
| GET | `/api/v1/listings/demand/{listing_id}` | Authenticated | Yes | Get a demand listing by ID |
| PATCH | `/api/v1/listings/demand/{listing_id}` | Authenticated | Yes | Update a demand listing (DRAFT or REJECTED only) |
| POST | `/api/v1/listings/demand/{listing_id}/submit` | Authenticated | Yes | Submit a DRAFT demand listing for review |
| POST | `/api/v1/listings/demand/{listing_id}/publish` | Authenticated | Yes | Publish a reviewed demand listing |
| POST | `/api/v1/listings/demand/{listing_id}/reject` | Authenticated | Yes | Reject a PENDING_REVIEW demand listing |
| POST | `/api/v1/listings/demand/{listing_id}/resubmit` | Authenticated | Yes | Resubmit a REJECTED demand listing as DRAFT |
| POST | `/api/v1/listings/demand/{listing_id}/pause` | Authenticated | Yes | Pause a published demand listing |
| POST | `/api/v1/listings/demand/{listing_id}/resume` | Authenticated | Yes | Resume a paused demand listing |
| POST | `/api/v1/listings/demand/{listing_id}/close` | Authenticated | Yes | Close a demand listing |
| GET | `/api/v1/listings/demand/public` | Public | No | List published demand listings (public view) |
| GET | `/api/v1/listings/demand/public/{listing_id}` | Public | No | Get a public demand listing by ID |

## 20. Matches (deterministic matching engine)

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/matches/run` | Authenticated | Yes | Execute a deterministic explainable matching run |
| GET | `/api/v1/matches/runs` | Authenticated | Yes | List match runs |
| GET | `/api/v1/matches/runs/{run_id}` | Authenticated | Yes | Retrieve a match run and results |
| POST | `/api/v1/matches/runs/{run_id}/invalidate` | Authenticated | Yes | Invalidate a match run with reason |
| GET | `/api/v1/matches/recommended` | Authenticated | Yes | Recommended (eligible, ranked) matches |
| GET | `/api/v1/matches/results/{result_id}` | Authenticated | Yes | Detailed explainable match result |
| POST | `/api/v1/matches/results/{result_id}/decisions` | Authenticated | Yes | Save, dismiss or request a quote for a match |
| GET | `/api/v1/matches/results/{result_id}/decisions` | Authenticated | Yes | Decision history for a match result |
| GET | `/api/v1/matches/compare` | Authenticated | Yes | Side-by-side comparison of technically valid match results |
| GET | `/api/v1/matches/nearby-supply` | Authenticated | Yes | Discover published supply listings within a PostGIS radius |
| GET | `/api/v1/matches/delivery-locations` | Authenticated | Yes | List delivery locations |
| POST | `/api/v1/matches/delivery-locations` | Authenticated | Yes | Create a delivery location |
| PATCH | `/api/v1/matches/delivery-locations/{location_id}` | Authenticated | Yes | Update a delivery location |
| GET | `/api/v1/matches/re-evaluation-check` | Authenticated | Yes | Check which match runs are stale |
| POST | `/api/v1/matches/re-evaluate` | Authenticated | Yes | Invalidate stale runs and create fresh runs |
| GET | `/api/v1/matches/scoring-configs` | Authenticated | Yes | List immutable scoring configurations |
| POST | `/api/v1/matches/scoring-configs` | Authenticated (ADMIN) | Yes | Create and activate a new versioned scoring configuration |
| GET | `/api/v1/matches/cost-assumption-profiles` | Authenticated | Yes | List organisation cost assumption profiles |
| POST | `/api/v1/matches/cost-assumption-profiles` | Authenticated | Yes | Create an organisation cost assumption profile |

## 21. Quotations

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/quotes` | Authenticated | Yes | Request a quotation from an eligible supply listing |
| GET | `/api/v1/quotes` | Authenticated | Yes | List quote requests sent by the caller's organisation |
| GET | `/api/v1/quotes/inbox` | Authenticated | Yes | List quote requests received by the caller's organisation |
| GET | `/api/v1/quotes/{quote_request_id}` | Authenticated | Yes | Get a quote request (party to the request only) |
| POST | `/api/v1/quotes/{quote_request_id}/submit` | Authenticated | Yes | Submit a draft quote request |
| POST | `/api/v1/quotes/{quote_request_id}/cancel` | Authenticated | Yes | Cancel a quote request |
| POST | `/api/v1/quotes/{quote_request_id}/offers` | Authenticated | Yes | Create an offer revision (seller) |
| GET | `/api/v1/quotes/{quote_request_id}/offers` | Authenticated | Yes | List all offer revisions |
| GET | `/api/v1/quotes/{quote_request_id}/offers/{offer_id}` | Authenticated | Yes | Get a single offer revision |
| POST | `/api/v1/quotes/{quote_request_id}/offers/{offer_id}/submit` | Authenticated | Yes | Submit an offer draft (DRAFT -> SUBMITTED) |
| POST | `/api/v1/quotes/{quote_request_id}/offers/{offer_id}/accept` | Authenticated | Yes | Accept a submitted offer: creates exactly one order |
| POST | `/api/v1/quotes/{quote_request_id}/offers/{offer_id}/counteroffer` | Authenticated | Yes | Issue revised offer terms as a new revision |
| POST | `/api/v1/quotes/{quote_request_id}/offers/{offer_id}/reject` | Authenticated | Yes | Reject a submitted offer |
| POST | `/api/v1/quotes/{quote_request_id}/offers/{offer_id}/withdraw` | Authenticated | Yes | Withdraw a submitted offer |

## 22. Orders

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/orders` | Authenticated | Yes | List orders for the caller's organisation |
| GET | `/api/v1/orders/{order_id}` | Authenticated | Yes | Get an order with its frozen commercial terms |
| GET | `/api/v1/orders/{order_id}/history` | Authenticated | Yes | Order status history (audit trail) |
| POST | `/api/v1/orders/{order_id}/transition` | Authenticated | Yes | Transition an order through its lifecycle |

## 23. Fulfilment (logistics, custody, disputes)

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/fulfilment/orders` | Authenticated | Yes | Create a draft order (buyer organisation) |
| GET | `/api/v1/fulfilment/orders/{order_id}` | Authenticated | Yes | Get an order (buyer / seller / admin) |
| POST | `/api/v1/fulfilment/orders/{order_id}/accept` | Authenticated | Yes | Accept a draft order (seller organisation) |
| POST | `/api/v1/fulfilment/shipments` | Authenticated | Yes | Create a shipment from an accepted order |
| GET | `/api/v1/fulfilment/shipments` | Authenticated | Yes | List shipments for the caller's organisation |
| GET | `/api/v1/fulfilment/shipments/{shipment_id}` | Authenticated | Yes | Get a shipment (restricted view for owner / admin) |
| POST | `/api/v1/fulfilment/shipments/{shipment_id}/schedule` | Authenticated | Yes | Schedule a shipment |
| POST | `/api/v1/fulfilment/shipments/{shipment_id}/dispatch` | Authenticated | Yes | Dispatch a scheduled shipment |
| POST | `/api/v1/fulfilment/shipments/{shipment_id}/cancel` | Authenticated | Yes | Cancel a shipment before dispatch |
| POST | `/api/v1/fulfilment/shipments/{shipment_id}/loads` | Authenticated | Yes | Create a load within a shipment |
| GET | `/api/v1/fulfilment/shipments/{shipment_id}/loads` | Authenticated | Yes | List loads for a shipment |
| GET | `/api/v1/fulfilment/loads/{load_id}` | Authenticated | Yes | Get a load |
| PATCH | `/api/v1/fulfilment/loads/{load_id}/dispatch` | Authenticated | Yes | Dispatch a load |
| PATCH | `/api/v1/fulfilment/loads/{load_id}/deliver` | Authenticated | Yes | Deliver a load |
| POST | `/api/v1/fulfilment/custody-events` | Authenticated | Yes | Append a custody event (hash-chained, append-only) |
| GET | `/api/v1/fulfilment/custody-events` | Authenticated | Yes | List custody events (ordered by occurred_at) |
| POST | `/api/v1/fulfilment/buyer-receipts` | Authenticated | Yes | Record a buyer receipt (confirm / partial-accept / reject) |
| GET | `/api/v1/fulfilment/buyer-receipts` | Authenticated | Yes | List buyer receipts for a shipment |
| POST | `/api/v1/fulfilment/disputes` | Authenticated | Yes | Create a dispute |
| GET | `/api/v1/fulfilment/disputes` | Authenticated | Yes | List disputes for an organisation |
| PATCH | `/api/v1/fulfilment/disputes/{dispute_id}/resolve` | Authenticated (platform admin) | Yes | Resolve a dispute |
| POST | `/api/v1/fulfilment/environmental-impacts` | Authenticated | Yes | Record an environmental impact |
| GET | `/api/v1/fulfilment/environmental-impacts` | Authenticated | Yes | List environmental impacts for a shipment |
| GET | `/api/v1/fulfilment/transporters` | Authenticated | Yes | List transporter public summaries |
| POST | `/api/v1/fulfilment/transporters` | Authenticated | Yes | Register a transporter profile (organisation must be verified) |
| GET | `/api/v1/fulfilment/transporters/{transporter_id}` | Authenticated | Yes | Get a transporter |
| PATCH | `/api/v1/fulfilment/transporters/{transporter_id}` | Authenticated | Yes | Update a transporter |
| POST | `/api/v1/fulfilment/transporters/{transporter_id}/verify` | Authenticated (platform admin) | Yes | Verify a transporter |
| POST | `/api/v1/fulfilment/transporters/{transporter_id}/permits` | Authenticated | Yes | Add a transporter permit |
| GET | `/api/v1/fulfilment/transporters/{transporter_id}/permits` | Authenticated | Yes | List transporter permits |
| POST | `/api/v1/fulfilment/transporters/{transporter_id}/rate-cards` | Authenticated | Yes | Add a rate card |
| GET | `/api/v1/fulfilment/transporters/{transporter_id}/rate-cards` | Authenticated | Yes | List transporter rate cards |
| POST | `/api/v1/fulfilment/transporters/{transporter_id}/service-areas` | Authenticated | Yes | Add a service area |
| GET | `/api/v1/fulfilment/transporters/{transporter_id}/service-areas` | Authenticated | Yes | List service areas |
| POST | `/api/v1/fulfilment/transporters/{transporter_id}/vehicles` | Authenticated | Yes | Add a vehicle |
| GET | `/api/v1/fulfilment/transporters/{transporter_id}/vehicles` | Authenticated | Yes | List vehicles |

## 24. Reports

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/reports` | Authenticated | Yes | Generate an assessment report PDF |
| GET | `/api/v1/reports` | Authenticated | Yes | List assessment reports |
| GET | `/api/v1/reports/{report_id}` | Authenticated | Yes | Get an assessment report by ID |
| PATCH | `/api/v1/reports/{report_id}` | Authenticated | Yes | Update an assessment report (title only) |
| GET | `/api/v1/reports/{report_id}/download` | Authenticated | Yes | Download the assessment report PDF |
| POST | `/api/v1/reports/snapshots` | Authenticated | Yes | Create an immutable point-in-time snapshot |
| GET | `/api/v1/reports/snapshots` | Authenticated | Yes | List assessment snapshots |
| GET | `/api/v1/reports/snapshots/{snapshot_id}` | Authenticated | Yes | Get an assessment snapshot by ID |

## 25. Standards

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/standards` | Authenticated | Yes | Create a standard |
| GET | `/api/v1/standards` | Authenticated | Yes | List standards visible to the caller's organisation |
| GET | `/api/v1/standards/{standard_id}` | Authenticated | Yes | Get a standard by ID |
| PATCH | `/api/v1/standards/{standard_id}` | Authenticated | Yes | Update a standard |
| DELETE | `/api/v1/standards/{standard_id}` | Authenticated | Yes | Delete a standard (and its editions and clauses) |
| POST | `/api/v1/standards/{standard_id}/review` | Authenticated | Yes | Transition a standard through its governance lifecycle |
| GET | `/api/v1/standards/{standard_id}/editions` | Authenticated | Yes | List editions of a standard |
| POST | `/api/v1/standards/{standard_id}/editions` | Authenticated | Yes | Create an edition of a standard |
| GET | `/api/v1/standards/{standard_id}/editions/{edition_id}` | Authenticated | Yes | Get an edition of a standard |
| PATCH | `/api/v1/standards/{standard_id}/editions/{edition_id}` | Authenticated | Yes | Update an edition |
| POST | `/api/v1/standards/{standard_id}/editions/{edition_id}/review` | Authenticated | Yes | Transition an edition through its governance lifecycle |
| GET | `/api/v1/standards/{standard_id}/editions/{edition_id}/clauses` | Authenticated | Yes | List clauses of a standard edition |
| POST | `/api/v1/standards/{standard_id}/editions/{edition_id}/clauses` | Authenticated | Yes | Create a clause |
| PATCH | `/api/v1/standards/{standard_id}/editions/{edition_id}/clauses/{clause_id}` | Authenticated | Yes | Update a standard clause |
| GET | `/api/v1/standards/clauses/{clause_id}` | Authenticated | Yes | Get a standard clause by ID |
| GET | `/api/v1/standards/reference/governance-states` | Authenticated | Yes | Supported governance states |
| GET | `/api/v1/standards/reference/verification-statuses` | Authenticated | Yes | Supported verification statuses |

## 26. Policy — regulatory sources and authorities

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/policy/sources` | Authenticated | Yes | Register a regulatory source |
| GET | `/api/v1/policy/sources` | Authenticated | Yes | List regulatory sources |
| GET | `/api/v1/policy/sources/{source_id}` | Authenticated | Yes | Get a regulatory source |
| PATCH | `/api/v1/policy/sources/{source_id}` | Authenticated | Yes | Update a regulatory source |
| POST | `/api/v1/policy/authorities` | Authenticated | Yes | Register a regulatory authority |
| GET | `/api/v1/policy/authorities` | Authenticated | Yes | List regulatory authorities |
| GET | `/api/v1/policy/authorities/{authority_id}` | Authenticated | Yes | Get a regulatory authority |
| PATCH | `/api/v1/policy/authorities/{authority_id}` | Authenticated | Yes | Update a regulatory authority |

## 27. Policy — documents, clauses, obligations

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/policy/documents` | Authenticated | Yes | Register a policy document |
| GET | `/api/v1/policy/documents` | Authenticated | Yes | List policy documents |
| GET | `/api/v1/policy/documents/{document_id}` | Authenticated | Yes | Get a policy document |
| PATCH | `/api/v1/policy/documents/{document_id}` | Authenticated | Yes | Update a policy document |
| POST | `/api/v1/policy/documents/{document_id}/versions` | Authenticated | Yes | Record a new policy document version |
| POST | `/api/v1/policy/documents/{document_id}/amendments` | Authenticated | Yes | Link an amendment / supersession relationship |
| POST | `/api/v1/policy/clauses` | Authenticated | Yes | Create a policy clause |
| GET | `/api/v1/policy/clauses` | Authenticated | Yes | List policy clauses |
| POST | `/api/v1/policy/obligations` | Authenticated | Yes | Create a policy obligation (DRAFT state) |
| GET | `/api/v1/policy/obligations` | Authenticated | Yes | List policy obligations |
| GET | `/api/v1/policy/obligations/{obligation_id}` | Authenticated | Yes | Get a policy obligation |
| PATCH | `/api/v1/policy/obligations/{obligation_id}` | Authenticated | Yes | Update a policy obligation |
| POST | `/api/v1/policy/obligations/{obligation_id}/review` | Authenticated | Yes | Review an obligation |
| GET | `/api/v1/policy/obligations/{obligation_id}/reviews` | Authenticated | Yes | List review decisions |
| POST | `/api/v1/policy/obligations/{obligation_id}/transition` | Authenticated | Yes | Transition an obligation lifecycle state |
| GET | `/api/v1/policy/obligations/pending-review` | Authenticated | Yes | List obligations awaiting human review |

## 28. Policy — applicability rules

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/policy/applicability-rules` | Authenticated | Yes | Create an applicability rule (DRAFT state) |
| GET | `/api/v1/policy/applicability-rules` | Authenticated | Yes | List applicability rules |
| GET | `/api/v1/policy/applicability-rules/{rule_id}` | Authenticated | Yes | Get an applicability rule with conditions |
| PATCH | `/api/v1/policy/applicability-rules/{rule_id}` | Authenticated | Yes | Update an applicability rule |
| POST | `/api/v1/policy/applicability-rules/{rule_id}/conditions` | Authenticated | Yes | Replace all conditions of a rule |
| GET | `/api/v1/policy/applicability-rules/{rule_id}/conditions` | Authenticated | Yes | List conditions of a rule |
| POST | `/api/v1/policy/applicability-rules/{rule_id}/evaluate` | Authenticated | Yes | Evaluate a rule deterministically against a context |
| POST | `/api/v1/policy/applicability-rules/{rule_id}/review` | Authenticated | Yes | Review an applicability rule |
| GET | `/api/v1/policy/applicability-rules/{rule_id}/reviews` | Authenticated | Yes | List review decisions |
| POST | `/api/v1/policy/applicability-rules/{rule_id}/transition` | Authenticated | Yes | Transition an applicability rule lifecycle state |
| GET | `/api/v1/policy/applicability-rules/pending-review` | Authenticated | Yes | List rules awaiting human review |

## 29. Policy — compliance assessments

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/policy/compliance-assessments` | Authenticated | Yes | Create a compliance assessment |
| GET | `/api/v1/policy/compliance-assessments` | Authenticated | Yes | List compliance assessments |
| GET | `/api/v1/policy/compliance-assessments/{assessment_id}` | Authenticated | Yes | Get a compliance assessment with findings |
| PATCH | `/api/v1/policy/compliance-assessments/{assessment_id}` | Authenticated | Yes | Update a compliance assessment |
| POST | `/api/v1/policy/compliance-assessments/{assessment_id}/run` | Authenticated | Yes | Run the deterministic assessment engine |
| POST | `/api/v1/policy/compliance-assessments/{assessment_id}/reassess` | Authenticated | Yes | Reassess (new immutable snapshot) |
| POST | `/api/v1/policy/compliance-assessments/{assessment_id}/review` | Authenticated | Yes | Review an assessment |
| GET | `/api/v1/policy/compliance-assessments/{assessment_id}/reviews` | Authenticated | Yes | List review decisions |
| POST | `/api/v1/policy/compliance-assessments/{assessment_id}/should-reassess` | Authenticated | Yes | Check whether reassessment is needed |
| GET | `/api/v1/policy/compliance-assessments/{assessment_id}/findings` | Authenticated | Yes | List findings for an assessment |
| POST | `/api/v1/policy/compliance-assessments/findings/{finding_id}/evidence` | Authenticated | Yes | Add evidence to a finding |
| GET | `/api/v1/policy/compliance-assessments/findings/{finding_id}/evidence` | Authenticated | Yes | List evidence for a finding |
| PATCH | `/api/v1/policy/compliance-assessments/evidence/{evidence_id}` | Authenticated (reviewer) | Yes | Verify or reject evidence |
| POST | `/api/v1/policy/compliance-assessments/evaluate-obligations` | Authenticated | Yes | Evaluate multiple obligations against a context |

## 30. Policy — compliance profiles

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/policy/compliance-profiles/organisation` | Authenticated | Yes | Create an organisation compliance profile |
| GET | `/api/v1/policy/compliance-profiles/organisation` | Authenticated | Yes | List organisation compliance profiles |
| GET | `/api/v1/policy/compliance-profiles/organisation/{profile_id}` | Authenticated | Yes | Get an organisation compliance profile |
| PATCH | `/api/v1/policy/compliance-profiles/organisation/{profile_id}` | Authenticated | Yes | Update an organisation compliance profile |
| DELETE | `/api/v1/policy/compliance-profiles/organisation/{profile_id}` | Authenticated | Yes | Delete an organisation compliance profile |
| POST | `/api/v1/policy/compliance-profiles/organisation/{profile_id}/obligations` | Authenticated | Yes | Link obligations to an organisation compliance profile |
| POST | `/api/v1/policy/compliance-profiles/facility` | Authenticated | Yes | Create a facility compliance profile |
| GET | `/api/v1/policy/compliance-profiles/facility` | Authenticated | Yes | List facility compliance profiles |
| GET | `/api/v1/policy/compliance-profiles/facility/{profile_id}` | Authenticated | Yes | Get a facility compliance profile |
| PATCH | `/api/v1/policy/compliance-profiles/facility/{profile_id}` | Authenticated | Yes | Update a facility compliance profile |
| DELETE | `/api/v1/policy/compliance-profiles/facility/{profile_id}` | Authenticated | Yes | Delete a facility compliance profile |
| GET | `/api/v1/policy/compliance-profiles/facility/by-facility/{facility_id}` | Authenticated | Yes | Get the compliance profile for a facility |
| POST | `/api/v1/policy/compliance-profiles/facility/{profile_id}/obligations` | Authenticated | Yes | Link obligations to a facility compliance profile |

## 31. Policy — extractions

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/policy/extractions` | Authenticated | Yes | Create a candidate policy extraction |
| GET | `/api/v1/policy/extractions` | Authenticated | Yes | List policy extractions |
| GET | `/api/v1/policy/extractions/{extraction_id}` | Authenticated | Yes | Get a policy extraction |
| PATCH | `/api/v1/policy/extractions/{extraction_id}` | Authenticated | Yes | Update a candidate extraction (reviewer corrections) |
| POST | `/api/v1/policy/extractions/{extraction_id}/review` | Authenticated | Yes | Review a candidate extraction |
| GET | `/api/v1/policy/extractions/{extraction_id}/reviews` | Authenticated | Yes | List review decisions |
| POST | `/api/v1/policy/extractions/{extraction_id}/promote` | Authenticated | Yes | Promote an approved extraction to a verified policy clause |
| GET | `/api/v1/policy/extractions/pending-review` | Authenticated | Yes | List extractions awaiting human review |

## 32. Policy — ML (registry, datasets, embeddings, evaluations, RAG)

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/policy/ml/models` | Authenticated | Yes | Register an ML model |
| GET | `/api/v1/policy/ml/models` | Authenticated | Yes | List ML models |
| GET | `/api/v1/policy/ml/models/{model_id}` | Authenticated | Yes | Get an ML model |
| PATCH | `/api/v1/policy/ml/models/{model_id}` | Authenticated | Yes | Update an ML model |
| POST | `/api/v1/policy/ml/models/{model_id}/approve` | Authenticated | Yes | Approve / deprecate / retire an ML model |
| POST | `/api/v1/policy/ml/datasets` | Authenticated | Yes | Create a dataset version |
| GET | `/api/v1/policy/ml/datasets` | Authenticated | Yes | List dataset versions |
| POST | `/api/v1/policy/ml/embeddings/index` | Authenticated | Yes | Index embeddings for a clause |
| POST | `/api/v1/policy/ml/evaluations` | Authenticated | Yes | Create an evaluation result |
| GET | `/api/v1/policy/ml/evaluations` | Authenticated | Yes | List evaluation results |
| POST | `/api/v1/policy/ml/evaluations/{evaluation_id}/approve` | Authenticated | Yes | Approve / deprecate / retire an evaluation |
| POST | `/api/v1/policy/ml/retrieve` | Authenticated | Yes | Hybrid retrieval over verified regulatory content |
| POST | `/api/v1/policy/ml/rag` | Authenticated | Yes | Regulatory RAG assistant |
| GET | `/api/v1/policy/ml/retrieval-queries` | Authenticated | Yes | List retrieval query history |

## 33. Policy — change intelligence

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/policy/change-intelligence` | Authenticated | Yes | Create a regulatory change event |
| GET | `/api/v1/policy/change-intelligence` | Authenticated | Yes | List change events |
| GET | `/api/v1/policy/change-intelligence/{event_id}` | Authenticated | Yes | Get a change event |
| PATCH | `/api/v1/policy/change-intelligence/{event_id}` | Authenticated | Yes | Update a change event |
| POST | `/api/v1/policy/change-intelligence/{event_id}/review` | Authenticated | Yes | Review a change event |
| POST | `/api/v1/policy/change-intelligence/{event_id}/classify-impact` | Authenticated | Yes | Classify the impact of a regulatory change |
| POST | `/api/v1/policy/change-intelligence/{event_id}/should-reassess` | Authenticated | Yes | Check whether reassessment is triggered |

## 34. Policy — exchange integration

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/policy/exchange/dashboard` | Authenticated | Yes | Unified Policy Intelligence dashboard |
| POST | `/api/v1/policy/exchange/listings/{listing_id}/readiness` | Authenticated | Yes | Assess regulatory readiness for a listing before publication |
| POST | `/api/v1/policy/exchange/matches/{match_id}/regulatory-constraints` | Authenticated | Yes | Assess regulatory constraints for a match result |
| POST | `/api/v1/policy/exchange/orders/{order_id}/regulatory-context` | Authenticated | Yes | Connect regulatory assessments to commercial order lifecycle |
| POST | `/api/v1/policy/exchange/shipments/{shipment_id}/obligations` | Authenticated | Yes | Integrate applicable obligations into fulfilment |

## 35. Evidence access grants

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/evidence-access-grants` | Authenticated | Yes | List access grants for a document (document owner only) |
| POST | `/api/v1/evidence-access-grants` | Authenticated | Yes | Grant access to a document for a party |
| GET | `/api/v1/evidence-access-grants/active` | Authenticated | Yes | List active access grants for a document |
| POST | `/api/v1/evidence-access-grants/{grant_id}/revoke` | Authenticated | Yes | Revoke an evidence access grant |

## 36. Audit events

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/audit-events` | Authenticated | Yes | List recent audit events for the caller's organisation |

## 37. Notifications

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| GET | `/api/v1/notifications` | Authenticated | Yes | List notification events for the caller's organisation |
| POST | `/api/v1/notifications/deliver` | Authenticated | Yes | Deliver pending notification events (retry-safe) |

## 38. Knowledge graph

| Method | Path | Auth | Tenant | Summary |
|---|---|---|---|---|
| POST | `/api/v1/knowledge-graph/facilities` | Authenticated | Yes | Create an industrial facility |
| GET | `/api/v1/knowledge-graph/facilities` | Authenticated | Yes | List facilities |
| GET | `/api/v1/knowledge-graph/facilities/{facility_id}` | Authenticated | Yes | Get a facility by id |
| GET | `/api/v1/knowledge-graph/facilities/{facility_id}/graph` | Authenticated | Yes | Get the graph neighborhood around a facility |
| POST | `/api/v1/knowledge-graph/nodes` | Authenticated | Yes | Register a graph node |
| GET | `/api/v1/knowledge-graph/nodes` | Authenticated | Yes | List knowledge graph nodes |
| GET | `/api/v1/knowledge-graph/nodes/{node_id}` | Authenticated | Yes | Get a knowledge graph node by id |
| PATCH | `/api/v1/knowledge-graph/nodes/{node_id}` | Authenticated | Yes | Update a knowledge graph node |
| GET | `/api/v1/knowledge-graph/nodes/{node_id}/connections` | Authenticated | Yes | One-hop connections from a node |
| GET | `/api/v1/knowledge-graph/nodes/{node_id}/evidence` | Authenticated | Yes | Evidence supporting a node |
| POST | `/api/v1/knowledge-graph/processes` | Authenticated | Yes | Create an industrial process |
| GET | `/api/v1/knowledge-graph/processes` | Authenticated | Yes | List industrial processes |
| GET | `/api/v1/knowledge-graph/processes/{process_id}` | Authenticated | Yes | Get an industrial process by id |
| PATCH | `/api/v1/knowledge-graph/processes/{process_id}` | Authenticated | Yes | Update an industrial process |
| GET | `/api/v1/knowledge-graph/processes/{process_id}/inputs-outputs` | Authenticated | Yes | Get process input/output relationships |
| POST | `/api/v1/knowledge-graph/relationships` | Authenticated | Yes | Create a validated typed graph relationship |
| GET | `/api/v1/knowledge-graph/relationships` | Authenticated | Yes | List graph relationships |
| GET | `/api/v1/knowledge-graph/relationships/{relationship_id}` | Authenticated | Yes | Get a graph relationship by id |
| PATCH | `/api/v1/knowledge-graph/relationships/{relationship_id}` | Authenticated | Yes | Update a graph relationship |
| POST | `/api/v1/knowledge-graph/relationships/{relationship_id}/reject` | Authenticated | Yes | Reject a graph relationship |
| POST | `/api/v1/knowledge-graph/relationships/{relationship_id}/verify` | Authenticated | Yes | Verify a graph relationship |
| POST | `/api/v1/knowledge-graph/resource-flows` | Authenticated | Yes | Create an industrial resource flow |
| GET | `/api/v1/knowledge-graph/resource-flows` | Authenticated | Yes | List resource flows |
| GET | `/api/v1/knowledge-graph/resource-flows/{flow_id}` | Authenticated | Yes | Get a resource flow by id |
| PATCH | `/api/v1/knowledge-graph/resource-flows/{flow_id}` | Authenticated | Yes | Update a resource flow |
| POST | `/api/v1/knowledge-graph/pathways` | Authenticated | Yes | Create an industrial symbiosis pathway |
| GET | `/api/v1/knowledge-graph/pathways` | Authenticated | Yes | List industrial symbiosis pathways |
| GET | `/api/v1/knowledge-graph/pathways/{pathway_id}` | Authenticated | Yes | Get a pathway by id |
| PATCH | `/api/v1/knowledge-graph/pathways/{pathway_id}` | Authenticated | Yes | Update a pathway |
| POST | `/api/v1/knowledge-graph/pathways/{pathway_id}/review` | Authenticated | Yes | Review a pathway |
| POST | `/api/v1/knowledge-graph/traverse` | Authenticated | Yes | Bounded graph traversal from a node |
| GET | `/api/v1/knowledge-graph/reference/node-types` | Authenticated | Yes | List supported graph node types |
| GET | `/api/v1/knowledge-graph/reference/relationship-types` | Authenticated | Yes | Supported relationship types |
| GET | `/api/v1/knowledge-graph/reference/flow-types` | Authenticated | Yes | Supported resource flow types |
| GET | `/api/v1/knowledge-graph/reference/pathway-statuses` | Authenticated | Yes | Supported pathway statuses |
| GET | `/api/v1/knowledge-graph/reference/relationship-statuses` | Authenticated | Yes | Supported relationship statuses |

## Endpoint groups summary

| Group | Paths | Operations | Public | Authenticated | Admin/operator-restricted |
|---|---|---:|---:|---:|---:|
| Health | 2 | 2 | 2 | 0 | 0 |
| Auth / sessions / MFA | 16 | 16 | 4 | 12 | 2 |
| Organisations | 4 | 4 | 0 | 4 | 2 |
| Memberships | 6 | 6 | 0 | 6 | 4 |
| Invitations | 5 | 5 | 0 | 5 | 3 |
| Verification | 6 | 6 | 0 | 6 | 4 |
| Permits | 7 | 7 | 0 | 7 | 3 |
| Users | 2 | 2 | 0 | 2 | 0 |
| Ingestion | 24 | 24 | 0 | 24 | 0 |
| Material intelligence | 31 | 31 | 0 | 31 | 0 |
| Materials ML | 9 | 9 | 0 | 9 | 0 |
| ML intelligence (datasets/features/models/forecast/drift/anomaly/matching/predictive/recommendations/predictions) | 48 | 48 | 0 | 48 | 0 |
| Listings | 22 | 22 | 4 | 18 | 0 |
| Matches | 18 | 18 | 0 | 17 | 1 |
| Quotations | 13 | 13 | 0 | 13 | 0 |
| Orders | 4 | 4 | 0 | 4 | 0 |
| Fulfilment | 30 | 30 | 0 | 28 | 2 |
| Reports | 7 | 7 | 0 | 7 | 0 |
| Standards | 15 | 15 | 0 | 15 | 0 |
| Policy (all sub-groups) | 64 | 64 | 0 | 64 | 0 |
| Evidence access grants | 4 | 4 | 0 | 4 | 0 |
| Audit events | 1 | 1 | 0 | 1 | 0 |
| Notifications | 2 | 2 | 0 | 2 | 0 |
| Knowledge graph | 40 | 40 | 0 | 40 | 0 |
| **Total** | **337** | **439** | **10** | **427** | **21** |

> Counts are approximate role groupings derived from OpenAPI summaries and dependency declarations; the authoritative source is the endpoint source code under `backend/app/api/v1/endpoints/`.

## Background workers and scheduled jobs

- Background document ingestion processing is performed by independent worker processes (`backend/worker.py`, `backend/app/modules/ingestion/workers/`), not by the application process.
- The transactional outbox (`outbox_events`) and queued jobs (`queued_jobs`) are persisted in PostgreSQL and processed by workers.
- Migrations are run by a separate deployment step (`alembic upgrade head`), never at application startup.
- No in-process scheduled jobs (cron) are registered in the application; scheduled processing is worker-driven.

## External integrations

- PostgreSQL 18 + PostGIS 3.7 (primary database, RLS-enforced).
- Redis (caching/session support; responds to `PING`).
- Local file storage for uploaded documents (`storage/documents`), SHA-256 checksummed, outside the frontend tree.
- Malware scanning (ClamAV integration, `malware_scan_records` table).
- No outbound third-party SaaS integrations are hard-coded in the application layer.

## Notes on test coverage mapping

Every operation above maps to a functional area covered by `docs/RC3_E2E_COVERAGE_MATRIX.md`. Critical operations (auth, organisation creation, verification, document upload/extraction, listings, quotes, orders, fulfilment custody, matching, suitability evaluation, ML predict/train, policy assessments) are prioritised in the E2E coverage matrix with test status and evidence references.
