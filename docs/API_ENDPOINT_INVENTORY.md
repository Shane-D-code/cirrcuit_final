# CIRCUIT — API Endpoint Inventory

Source of truth: live FastAPI application (`backend/app/main.py`, `backend/app/api/v1/router.py`).
Total endpoints: **439** HTTP operations across the registered routers.

| Method(s) | Path | Tags | Summary |
|---|---|---|---|
| POST | `/api/v1/anomalies/grouped` | ml-intelligence-anomalies | Detect anomalies grouped by a dimension |
| POST | `/api/v1/anomalies/multivariate` | ml-intelligence-anomalies | Detect multivariate anomalies for a material profile |
| POST | `/api/v1/anomalies/univariate` | ml-intelligence-anomalies | Detect univariate anomalies in a material property |
| GET | `/api/v1/audit-events` | audit | List recent audit events for the caller's organisation |
| GET | `/api/v1/auth/csrf-token` | authentication | Issue a CSRF token for cookie-authenticated endpoints |
| POST | `/api/v1/auth/login` | authentication | Authenticate and start a session |
| POST | `/api/v1/auth/logout` | authentication | Revoke the current refresh-token family and clear the cookie |
| GET | `/api/v1/auth/me` | authentication | Return the authenticated user |
| POST | `/api/v1/auth/refresh` | authentication | Rotate the refresh token and issue a new access token |
| POST | `/api/v1/auth/register` | authentication | Register a new organisation administrator |
| POST | `/api/v1/drift/detect` | ml-intelligence-drift | Run drift detection for a model's features |
| GET | `/api/v1/drift/records` | ml-intelligence-drift | List data drift records |
| GET | `/api/v1/evidence-access-grants` | evidence-access-grants | List access grants for a document (document owner only) |
| POST | `/api/v1/evidence-access-grants` | evidence-access-grants | Grant access to a document for a party |
| GET | `/api/v1/evidence-access-grants/active` | evidence-access-grants | List active access grants for a document (document owner only) |
| POST | `/api/v1/evidence-access-grants/{grant_id}/revoke` | evidence-access-grants | Revoke an evidence access grant |
| POST | `/api/v1/exchange/alerts` | ml-predictive-exchange | Create a predictive alert |
| GET | `/api/v1/exchange/alerts` | ml-predictive-exchange | List predictive alerts |
| GET | `/api/v1/exchange/conversions` | ml-predictive-exchange | List conversion predictions |
| GET | `/api/v1/exchange/cost-estimate` | ml-predictive-exchange | Estimate delivered cost for a supply-demand pair |
| GET | `/api/v1/exchange/costs` | ml-predictive-exchange | List cost estimates |
| GET | `/api/v1/exchange/listings/{listing_id}/conversion-prediction` | ml-predictive-exchange | Predict listing conversion probability |
| POST | `/api/v1/exchange/matches/rank` | ml-predictive-exchange | Rank match opportunities with deterministic eligibility first |
| GET | `/api/v1/exchange/opportunities` | ml-predictive-exchange | Identify exchange opportunities |
| GET | `/api/v1/exchange/opportunities/list` | ml-predictive-exchange | List exchange opportunities |
| GET | `/api/v1/exchange/opportunities/{opportunity_id}` | ml-predictive-exchange | Get an exchange opportunity by ID |
| GET | `/api/v1/exchange/orders/{order_id}/fulfilment-risk` | ml-predictive-exchange | Assess fulfilment risk for an order |
| GET | `/api/v1/exchange/risks` | ml-predictive-exchange | List fulfilment risk assessments |
| GET | `/api/v1/exchange/shipments/{shipment_id}/fulfilment-risk` | ml-predictive-exchange | Assess fulfilment risk for a shipment |
| GET | `/api/v1/forecasts` | ml-forecasting | List forecasts |
| POST | `/api/v1/forecasts/backtest` | ml-forecasting | Rolling backtest for forecast quality |
| POST | `/api/v1/forecasts/generate` | ml-forecasting | Generate and persist a forecast |
| POST | `/api/v1/forecasts/mark-stale` | ml-forecasting | Mark stale forecasts (older than max_age_hours) |
| POST | `/api/v1/forecasts/supply-demand` | ml-forecasting | Forecast supply or demand for a material category |
| GET | `/api/v1/forecasts/supply-demand-gap` | ml-forecasting | Analyze supply-demand gap for a material category |
| GET | `/api/v1/forecasts/{forecast_id}` | ml-forecasting | Get a forecast by ID |
| GET | `/api/v1/forecasts/{forecast_id}/accuracy` | ml-forecasting | Get forecast accuracy / backtest results |
| POST | `/api/v1/fulfilment/buyer-receipts` | fulfilment | Record a buyer receipt (confirm / partial-accept / reject) |
| GET | `/api/v1/fulfilment/buyer-receipts` | fulfilment | List buyer receipts for a shipment |
| POST | `/api/v1/fulfilment/custody-events` | fulfilment | Append a custody event (hash-chained, append-only) |
| GET | `/api/v1/fulfilment/custody-events` | fulfilment | List custody events for a shipment or order (ordered by occurred_at) |
| POST | `/api/v1/fulfilment/disputes` | fulfilment | Create a dispute |
| GET | `/api/v1/fulfilment/disputes` | fulfilment | List disputes for an organisation |
| PATCH | `/api/v1/fulfilment/disputes/{dispute_id}/resolve` | fulfilment | Resolve a dispute (platform admins only) |
| POST | `/api/v1/fulfilment/environmental-impacts` | fulfilment | Record an environmental impact |
| GET | `/api/v1/fulfilment/environmental-impacts` | fulfilment | List environmental impacts for a shipment |
| GET | `/api/v1/fulfilment/loads/{load_id}` | fulfilment | Get a load |
| PATCH | `/api/v1/fulfilment/loads/{load_id}/deliver` | fulfilment | Deliver a load (received weight must not exceed dispatch weight) |
| PATCH | `/api/v1/fulfilment/loads/{load_id}/dispatch` | fulfilment | Dispatch a load (dispatch weight required) |
| POST | `/api/v1/fulfilment/orders` | fulfilment | Create a draft order (buyer organisation) |
| GET | `/api/v1/fulfilment/orders/{order_id}` | fulfilment | Get an order (buyer / seller / admin) |
| POST | `/api/v1/fulfilment/orders/{order_id}/accept` | fulfilment | Accept a draft order (seller organisation) |
| POST | `/api/v1/fulfilment/shipments` | fulfilment | Create a shipment from an accepted order |
| GET | `/api/v1/fulfilment/shipments` | fulfilment | List shipments for the caller's organisation |
| GET | `/api/v1/fulfilment/shipments/{shipment_id}` | fulfilment | Get a shipment (restricted view for owner / admin) |
| POST | `/api/v1/fulfilment/shipments/{shipment_id}/cancel` | fulfilment | Cancel a shipment before dispatch |
| POST | `/api/v1/fulfilment/shipments/{shipment_id}/dispatch` | fulfilment | Dispatch a scheduled shipment |
| POST | `/api/v1/fulfilment/shipments/{shipment_id}/loads` | fulfilment | Create a load within a shipment |
| GET | `/api/v1/fulfilment/shipments/{shipment_id}/loads` | fulfilment | List loads for a shipment |
| PATCH | `/api/v1/fulfilment/shipments/{shipment_id}/schedule` | fulfilment | Schedule a shipment (set planned dispatch/delivery dates) |
| POST | `/api/v1/fulfilment/transporters` | fulfilment | Register a transporter profile (organisation must be verified) |
| GET | `/api/v1/fulfilment/transporters` | fulfilment | List transporter public summaries (contact details excluded) |
| GET | `/api/v1/fulfilment/transporters/{transporter_id}` | fulfilment | Get a transporter (restricted view for owner / admin) |
| PATCH | `/api/v1/fulfilment/transporters/{transporter_id}` | fulfilment | Update a transporter (owning organisation / admin) |
| POST | `/api/v1/fulfilment/transporters/{transporter_id}/permits` | fulfilment | Add a transporter permit |
| GET | `/api/v1/fulfilment/transporters/{transporter_id}/permits` | fulfilment | List transporter permits |
| POST | `/api/v1/fulfilment/transporters/{transporter_id}/rate-cards` | fulfilment | Add a rate card |
| GET | `/api/v1/fulfilment/transporters/{transporter_id}/rate-cards` | fulfilment | List transporter rate cards |
| POST | `/api/v1/fulfilment/transporters/{transporter_id}/service-areas` | fulfilment | Add a transporter service area |
| GET | `/api/v1/fulfilment/transporters/{transporter_id}/service-areas` | fulfilment | List transporter service areas |
| POST | `/api/v1/fulfilment/transporters/{transporter_id}/vehicles` | fulfilment | Add a vehicle |
| GET | `/api/v1/fulfilment/transporters/{transporter_id}/vehicles` | fulfilment | List transporter vehicles |
| POST | `/api/v1/fulfilment/transporters/{transporter_id}/verify` | fulfilment | Verify a transporter (platform admins only) |
| GET | `/api/v1/health` | health | Liveness check |
| GET | `/api/v1/health/ready` | health | Readiness check |
| POST | `/api/v1/ingestion/documents` | ingestion | Upload an industrial document (PDF, DOCX, XLSX or CSV) |
| GET | `/api/v1/ingestion/documents` | ingestion | List documents for the caller's organisation |
| GET | `/api/v1/ingestion/documents/{document_id}` | ingestion | Return document metadata and processing status |
| DELETE | `/api/v1/ingestion/documents/{document_id}` | ingestion | Soft-delete a document while retaining the stored original |
| PATCH | `/api/v1/ingestion/documents/{document_id}` | ingestion | Update document metadata (category, description, source reference) |
| POST | `/api/v1/ingestion/documents/{document_id}/archive` | ingestion | Archive a document without deleting its stored original |
| GET | `/api/v1/ingestion/documents/{document_id}/download` | ingestion | Download the original document |
| GET | `/api/v1/ingestion/documents/{document_id}/events` | ingestion | Return chronological processing events for a document |
| GET | `/api/v1/ingestion/documents/{document_id}/evidence/{evidence_id}` | ingestion | Return a specific evidence record |
| POST | `/api/v1/ingestion/documents/{document_id}/extract` | ingestion | Start scientific extraction for an ingested document |
| GET | `/api/v1/ingestion/documents/{document_id}/extraction` | ingestion | Return the latest extraction result for a document |
| GET | `/api/v1/ingestion/documents/{document_id}/extraction/compare` | ingestion | Compare two extraction versions |
| GET | `/api/v1/ingestion/documents/{document_id}/extraction/history` | ingestion | Return versioned extraction history for a document |
| GET | `/api/v1/ingestion/documents/{document_id}/jobs` | ingestion | List ingestion jobs for a document |
| GET | `/api/v1/ingestion/documents/{document_id}/materials` | ingestion | Return extracted material candidates for a document |
| GET | `/api/v1/ingestion/documents/{document_id}/properties` | ingestion | Return extracted properties for a document |
| GET | `/api/v1/ingestion/documents/{document_id}/quality-findings` | ingestion | Return quality findings for a document's latest extraction |
| POST | `/api/v1/ingestion/documents/{document_id}/reprocess` | ingestion | Request reprocessing of a document |
| GET | `/api/v1/ingestion/documents/{document_id}/stages` | ingestion | Return processing stages for a document's latest job |
| GET | `/api/v1/ingestion/jobs` | ingestion | List ingestion jobs for the caller's organisation |
| GET | `/api/v1/ingestion/jobs/{job_id}` | ingestion | Return a single ingestion job |
| POST | `/api/v1/ingestion/jobs/{job_id}/cancel` | ingestion | Cancel a running or queued ingestion job |
| POST | `/api/v1/ingestion/jobs/{job_id}/retry` | ingestion | Retry a failed or partial ingestion job |
| GET | `/api/v1/ingestion/jobs/{job_id}/stages` | ingestion | Return processing stages for a job |
| GET | `/api/v1/invitations` | invitations | List invitations for the caller's organisation |
| POST | `/api/v1/invitations` | invitations | Create an invitation (administrators only) |
| POST | `/api/v1/invitations/accept` | invitations | Accept an invitation |
| GET | `/api/v1/invitations/pending` | invitations | List pending invitations for the caller's organisation |
| POST | `/api/v1/invitations/{invitation_id}/revoke` | invitations | Revoke an invitation (administrators only) |
| POST | `/api/v1/knowledge-graph/facilities` | knowledge-graph | Create an industrial facility |
| GET | `/api/v1/knowledge-graph/facilities` | knowledge-graph | List facilities |
| GET | `/api/v1/knowledge-graph/facilities/{facility_id}` | knowledge-graph | Get a facility by id |
| GET | `/api/v1/knowledge-graph/facilities/{facility_id}/graph` | knowledge-graph | Get the graph neighborhood around a facility |
| POST | `/api/v1/knowledge-graph/nodes` | knowledge-graph | Register a graph node for a domain entity |
| GET | `/api/v1/knowledge-graph/nodes` | knowledge-graph | List knowledge graph nodes |
| GET | `/api/v1/knowledge-graph/nodes/{node_id}` | knowledge-graph | Get a knowledge graph node by id |
| PATCH | `/api/v1/knowledge-graph/nodes/{node_id}` | knowledge-graph | Update a knowledge graph node |
| GET | `/api/v1/knowledge-graph/nodes/{node_id}/connections` | knowledge-graph | One-hop connections from a node |
| GET | `/api/v1/knowledge-graph/nodes/{node_id}/evidence` | knowledge-graph | Evidence supporting a node |
| POST | `/api/v1/knowledge-graph/pathways` | knowledge-graph | Create an industrial symbiosis pathway |
| GET | `/api/v1/knowledge-graph/pathways` | knowledge-graph | List industrial symbiosis pathways |
| GET | `/api/v1/knowledge-graph/pathways/{pathway_id}` | knowledge-graph | Get an industrial symbiosis pathway by id |
| PATCH | `/api/v1/knowledge-graph/pathways/{pathway_id}` | knowledge-graph | Update an industrial symbiosis pathway |
| POST | `/api/v1/knowledge-graph/pathways/{pathway_id}/review` | knowledge-graph | Review an industrial symbiosis pathway |
| POST | `/api/v1/knowledge-graph/processes` | knowledge-graph | Create an industrial process |
| GET | `/api/v1/knowledge-graph/processes` | knowledge-graph | List industrial processes |
| GET | `/api/v1/knowledge-graph/processes/{process_id}` | knowledge-graph | Get an industrial process by id |
| PATCH | `/api/v1/knowledge-graph/processes/{process_id}` | knowledge-graph | Update an industrial process |
| GET | `/api/v1/knowledge-graph/processes/{process_id}/inputs-outputs` | knowledge-graph | Get process input/output relationships |
| GET | `/api/v1/knowledge-graph/reference/flow-types` | knowledge-graph | Supported resource flow types |
| GET | `/api/v1/knowledge-graph/reference/node-types` | knowledge-graph | List supported graph node types |
| GET | `/api/v1/knowledge-graph/reference/pathway-statuses` | knowledge-graph | Supported pathway statuses |
| GET | `/api/v1/knowledge-graph/reference/relationship-statuses` | knowledge-graph | Supported relationship statuses |
| GET | `/api/v1/knowledge-graph/reference/relationship-types` | knowledge-graph | Supported relationship types |
| POST | `/api/v1/knowledge-graph/relationships` | knowledge-graph | Create a validated typed graph relationship |
| GET | `/api/v1/knowledge-graph/relationships` | knowledge-graph | List graph relationships |
| GET | `/api/v1/knowledge-graph/relationships/{relationship_id}` | knowledge-graph | Get a graph relationship by id |
| PATCH | `/api/v1/knowledge-graph/relationships/{relationship_id}` | knowledge-graph | Update a graph relationship |
| POST | `/api/v1/knowledge-graph/relationships/{relationship_id}/reject` | knowledge-graph | Reject a graph relationship |
| POST | `/api/v1/knowledge-graph/relationships/{relationship_id}/verify` | knowledge-graph | Verify a graph relationship |
| POST | `/api/v1/knowledge-graph/resource-flows` | knowledge-graph | Create an industrial resource flow |
| GET | `/api/v1/knowledge-graph/resource-flows` | knowledge-graph | List resource flows |
| GET | `/api/v1/knowledge-graph/resource-flows/{flow_id}` | knowledge-graph | Get a resource flow by id |
| PATCH | `/api/v1/knowledge-graph/resource-flows/{flow_id}` | knowledge-graph | Update a resource flow |
| POST | `/api/v1/knowledge-graph/traverse` | knowledge-graph | Bounded graph traversal from a node |
| GET | `/api/v1/listings/demand` | listings | List demand listings for the caller's organisation |
| POST | `/api/v1/listings/demand` | listings | Create a demand listing (DRAFT) |
| GET | `/api/v1/listings/demand/public` | listings | List published demand listings (public view) |
| GET | `/api/v1/listings/demand/public/{listing_id}` | listings | Get a public demand listing by ID |
| GET | `/api/v1/listings/demand/{listing_id}` | listings | Get a demand listing by ID (owning organisation) |
| PATCH | `/api/v1/listings/demand/{listing_id}` | listings | Update a demand listing (DRAFT or REJECTED only) |
| POST | `/api/v1/listings/demand/{listing_id}/close` | listings | Close a demand listing |
| POST | `/api/v1/listings/demand/{listing_id}/pause` | listings | Pause a published demand listing |
| POST | `/api/v1/listings/demand/{listing_id}/publish` | listings | Publish a reviewed demand listing |
| POST | `/api/v1/listings/demand/{listing_id}/reject` | listings | Reject a PENDING_REVIEW demand listing |
| POST | `/api/v1/listings/demand/{listing_id}/resubmit` | listings | Resubmit a REJECTED demand listing as DRAFT |
| POST | `/api/v1/listings/demand/{listing_id}/resume` | listings | Resume a paused demand listing |
| POST | `/api/v1/listings/demand/{listing_id}/submit` | listings | Submit a DRAFT demand listing for review |
| GET | `/api/v1/listings/supply` | listings | List supply listings for the caller's organisation |
| POST | `/api/v1/listings/supply` | listings | Create a supply listing (DRAFT) |
| GET | `/api/v1/listings/supply/public` | listings | List published supply listings (public view) |
| GET | `/api/v1/listings/supply/public/{listing_id}` | listings | Get a public supply listing by ID |
| GET | `/api/v1/listings/supply/{listing_id}` | listings | Get a supply listing by ID (owning organisation) |
| PATCH | `/api/v1/listings/supply/{listing_id}` | listings | Update a supply listing (DRAFT or REJECTED only) |
| POST | `/api/v1/listings/supply/{listing_id}/close` | listings | Close a listing |
| POST | `/api/v1/listings/supply/{listing_id}/pause` | listings | Pause a published listing |
| POST | `/api/v1/listings/supply/{listing_id}/publish` | listings | Publish a reviewed listing (PENDING_REVIEW -> PUBLISHED) |
| POST | `/api/v1/listings/supply/{listing_id}/reject` | listings | Reject a PENDING_REVIEW listing (reviewer) |
| POST | `/api/v1/listings/supply/{listing_id}/resubmit` | listings | Resubmit a REJECTED listing as DRAFT |
| POST | `/api/v1/listings/supply/{listing_id}/resume` | listings | Resume a paused listing (PAUSED -> PUBLISHED) |
| POST | `/api/v1/listings/supply/{listing_id}/submit` | listings | Submit a DRAFT listing for review (DRAFT -> PENDING_REVIEW) |
| GET | `/api/v1/matches/compare` | matches | Side-by-side comparison of technically valid match results |
| GET | `/api/v1/matches/cost-assumption-profiles` | matches | List organisation cost assumption profiles |
| POST | `/api/v1/matches/cost-assumption-profiles` | matches | Create an organisation cost assumption profile (audited) |
| GET | `/api/v1/matches/delivery-locations` | matches | List delivery locations for the authenticated organisation |
| POST | `/api/v1/matches/delivery-locations` | matches | Create a delivery location (audited, tenant-scoped) |
| PATCH | `/api/v1/matches/delivery-locations/{location_id}` | matches | Update a delivery location (audited, tenant-scoped) |
| GET | `/api/v1/matches/nearby-supply` | matches | Discover published supply listings within a PostGIS straight-line radius |
| POST | `/api/v1/matches/re-evaluate` | matches | Invalidate stale runs and create linked fresh runs (audited) |
| GET | `/api/v1/matches/re-evaluation-check` | matches | Check which match runs are stale and need re-evaluation |
| GET | `/api/v1/matches/recommended` | matches | Recommended (eligible, ranked) matches from the latest or specified run |
| GET | `/api/v1/matches/results/{result_id}` | matches | Detailed explainable match result |
| POST | `/api/v1/matches/results/{result_id}/decisions` | matches | Save, dismiss or request a quote for a match (audited) |
| GET | `/api/v1/matches/results/{result_id}/decisions` | matches | Decision history for a match result |
| POST | `/api/v1/matches/run` | matches | Execute a deterministic explainable matching run (audited) |
| GET | `/api/v1/matches/runs` | matches | List match runs for the authenticated organisation |
| GET | `/api/v1/matches/runs/{run_id}` | matches | Retrieve a match run and its explainable results |
| POST | `/api/v1/matches/runs/{run_id}/invalidate` | matches | Invalidate a match run with reason (audited) |
| GET | `/api/v1/matches/scoring-configs` | matches | List immutable, documented scoring configurations |
| POST | `/api/v1/matches/scoring-configs` | matches | Create and activate a new versioned scoring configuration (admin, audited) |
| POST | `/api/v1/matching/rank` | ml-intelligence-matching | Rank match opportunities with deterministic eligibility first |
| GET | `/api/v1/matching/supply-demand-opportunities` | ml-intelligence-matching | Identify supply-demand opportunities |
| GET | `/api/v1/material-intelligence/aliases` | material-intelligence | List material aliases for the caller's organisation |
| POST | `/api/v1/material-intelligence/aliases` | material-intelligence | Create a material alias |
| GET | `/api/v1/material-intelligence/aliases/concepts/{concept_id}` | material-intelligence | List aliases for a material concept |
| GET | `/api/v1/material-intelligence/aliases/{alias_id}` | material-intelligence | Get a material alias by ID |
| PATCH | `/api/v1/material-intelligence/aliases/{alias_id}` | material-intelligence | Update a material alias |
| DELETE | `/api/v1/material-intelligence/aliases/{alias_id}` | material-intelligence | Delete a material alias |
| GET | `/api/v1/material-intelligence/applications` | material-intelligence | List industrial applications visible to the organisation |
| POST | `/api/v1/material-intelligence/applications` | material-intelligence | Create an industrial application |
| GET | `/api/v1/material-intelligence/applications/{application_id}` | material-intelligence | Get an industrial application by ID |
| PATCH | `/api/v1/material-intelligence/applications/{application_id}` | material-intelligence | Update an industrial application |
| DELETE | `/api/v1/material-intelligence/applications/{application_id}` | material-intelligence | Deactivate (soft-delete) an industrial application |
| GET | `/api/v1/material-intelligence/applications/{application_id}/requirements` | material-intelligence | List technical requirements for an application |
| POST | `/api/v1/material-intelligence/applications/{application_id}/requirements` | material-intelligence | Add a technical requirement to an application |
| GET | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}` | material-intelligence | Get a technical requirement by ID |
| PATCH | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}` | material-intelligence | Update a technical requirement |
| DELETE | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}` | material-intelligence | Delete a technical requirement |
| GET | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}/versions` | material-intelligence | List requirement versions |
| POST | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}/versions` | material-intelligence | Create a new requirement version snapshot |
| GET | `/api/v1/material-intelligence/applications/{application_id}/requirements/{requirement_id}/versions/{version_id}` | material-intelligence | Get a requirement version by ID |
| GET | `/api/v1/material-intelligence/material-concepts` | material-intelligence | List canonical material concepts |
| POST | `/api/v1/material-intelligence/material-concepts` | material-intelligence | Create a canonical material concept |
| POST | `/api/v1/material-intelligence/observations/compare` | material-intelligence | Compare two observations for comparability |
| GET | `/api/v1/material-intelligence/observations/pending-review-count` | material-intelligence | Count pending evidence reviews for the caller's organisation |
| GET | `/api/v1/material-intelligence/observations/{observation_id}` | material-intelligence | Get an observation by ID |
| POST | `/api/v1/material-intelligence/observations/{observation_id}/conditions` | material-intelligence | Create measurement conditions for an observation |
| GET | `/api/v1/material-intelligence/observations/{observation_id}/conditions` | material-intelligence | Get measurement conditions for an observation |
| PATCH | `/api/v1/material-intelligence/observations/{observation_id}/review` | material-intelligence | Review an observation |
| POST | `/api/v1/material-intelligence/observations/{observation_id}/review` | material-intelligence | Review an observation |
| POST | `/api/v1/material-intelligence/observations/{observation_id}/supersede` | material-intelligence | Supersede an observation |
| POST | `/api/v1/material-intelligence/observations/{observation_id}/validate` | material-intelligence | Validate a property observation against its property definition |
| GET | `/api/v1/material-intelligence/observations/{observation_id}/versions` | material-intelligence | List observation audit versions |
| POST | `/api/v1/material-intelligence/profiles` | material-intelligence | Create a material profile |
| GET | `/api/v1/material-intelligence/profiles` | material-intelligence | List material profiles |
| GET | `/api/v1/material-intelligence/profiles/{profile_id}` | material-intelligence | Get a material profile by ID |
| PATCH | `/api/v1/material-intelligence/profiles/{profile_id}` | material-intelligence | Update a material profile |
| GET | `/api/v1/material-intelligence/profiles/{profile_id}/completeness` | material-intelligence | Get profile completeness assessment |
| POST | `/api/v1/material-intelligence/profiles/{profile_id}/observations` | material-intelligence | Create a material property observation |
| GET | `/api/v1/material-intelligence/profiles/{profile_id}/observations` | material-intelligence | List observations for a profile |
| GET | `/api/v1/material-intelligence/profiles/{profile_id}/statistics` | material-intelligence | Get variability statistics for a profile |
| GET | `/api/v1/material-intelligence/property-definitions` | material-intelligence | List material property definitions |
| POST | `/api/v1/material-intelligence/property-definitions` | material-intelligence | Create a material property definition |
| GET | `/api/v1/material-intelligence/suitability` | material-intelligence | List suitability assessments for the organisation |
| POST | `/api/v1/material-intelligence/suitability/compare-multi` | material-intelligence | Evaluate one material profile against multiple applications |
| POST | `/api/v1/material-intelligence/suitability/evaluate` | material-intelligence | Evaluate a material profile against an application |
| GET | `/api/v1/material-intelligence/suitability/{assessment_id}` | material-intelligence | Get a suitability assessment by ID |
| GET | `/api/v1/material-intelligence/suitability/{assessment_id}/requirements` | material-intelligence | List per-requirement assessments for a suitability assessment |
| PATCH | `/api/v1/material-intelligence/suitability/{assessment_id}/status` | material-intelligence | Update a suitability assessment status |
| POST | `/api/v1/materials/anomalies/{anomaly_id}/review` | ml-material-quality | Review a material quality anomaly |
| POST | `/api/v1/materials/predictions/{prediction_record_id}/review` | ml-material-quality | Review a material property prediction |
| GET | `/api/v1/materials/{material_profile_id}/anomalies` | ml-material-quality | List anomalies for a material profile |
| POST | `/api/v1/materials/{material_profile_id}/detect-anomalies` | ml-material-quality | Detect anomalies for a material profile |
| POST | `/api/v1/materials/{material_profile_id}/predict-properties` | ml-material-quality | Predict material property values |
| POST | `/api/v1/materials/{material_profile_id}/predict-properties/train` | ml-material-quality | Train a property prediction model |
| GET | `/api/v1/materials/{material_profile_id}/predictions` | ml-material-quality | List property predictions for a material profile |
| GET | `/api/v1/materials/{material_profile_id}/quality-consistency` | ml-material-quality | Get quality consistency analysis |
| GET | `/api/v1/materials/{material_profile_id}/quality-history` | ml-material-quality | Get quality history (observations over time) |
| GET | `/api/v1/materials/{material_profile_id}/quality-profile` | ml-material-quality | Get consolidated material quality profile |
| GET | `/api/v1/memberships` | memberships | List memberships for the caller's organisation |
| POST | `/api/v1/memberships` | memberships | Create a membership (administrators only) |
| GET | `/api/v1/memberships/me` | memberships | List the caller's active memberships across organisations |
| POST | `/api/v1/memberships/switch` | memberships | Switch the caller's active organisation context |
| PATCH | `/api/v1/memberships/{membership_id}` | memberships | Update a membership status or role (administrators only) |
| POST | `/api/v1/memberships/{membership_id}/revoke` | memberships | Revoke a membership (administrators only) |
| POST | `/api/v1/mfa/disable` | mfa | Disable MFA (requires a valid code) |
| POST | `/api/v1/mfa/enrol/confirm` | mfa | Confirm MFA enrolment with a valid TOTP code |
| POST | `/api/v1/mfa/enrol/start` | mfa | Start MFA enrolment (returns secret, QR URI, recovery codes) |
| GET | `/api/v1/mfa/status` | mfa | Return MFA status for the current user |
| POST | `/api/v1/mfa/users/{user_id}/disable` | mfa | Admin: disable MFA for a user (break-glass) |
| GET | `/api/v1/mfa/users/{user_id}/status` | mfa | Admin: return MFA status for a user |
| POST | `/api/v1/mfa/verify` | mfa | Verify a TOTP or recovery code (MFA challenge) |
| GET | `/api/v1/ml-intelligence/datasets` | ml-intelligence | List dataset versions |
| POST | `/api/v1/ml-intelligence/datasets/extract` | ml-intelligence | Extract a versioned dataset from material observations |
| POST | `/api/v1/ml-intelligence/features/extract` | ml-intelligence | Extract material features for ML |
| POST | `/api/v1/ml-intelligence/features/validate` | ml-intelligence | Validate feature data quality |
| POST | `/api/v1/ml-intelligence/models` | ml-intelligence | Register an ML model |
| GET | `/api/v1/ml-intelligence/models` | ml-intelligence | List registered models |
| GET | `/api/v1/notifications` | notifications | List notification events for the caller's organisation |
| POST | `/api/v1/notifications/deliver` | notifications | Deliver pending notification events (retry-safe) |
| GET | `/api/v1/orders` | orders | List orders for the caller's organisation |
| GET | `/api/v1/orders/{order_id}` | orders | Get an order with its frozen commercial terms |
| GET | `/api/v1/orders/{order_id}/history` | orders | Order status history (audit trail of transitions) |
| POST | `/api/v1/orders/{order_id}/transition` | orders | Transition an order through its lifecycle (authorised actors only) |
| POST | `/api/v1/organisations` | organisations | Create an organisation record (administrators only) |
| GET | `/api/v1/organisations/me` | organisations | Return the caller's organisation |
| PATCH | `/api/v1/organisations/me` | organisations | Update the caller's organisation (administrators only) |
| GET | `/api/v1/organisations/{organisation_id}` | organisations | Return an organisation by ID within the caller's isolation boundary |
| GET | `/api/v1/permits` | permits | List permits for the caller's organisation |
| POST | `/api/v1/permits` | permits | Create a permit for a facility |
| GET | `/api/v1/permits/expired` | permits | List expired permits (platform operators only) |
| GET | `/api/v1/permits/expiring` | permits | List permits expiring within N days (platform operators only) |
| GET | `/api/v1/permits/{permit_id}` | permits | Get a permit by ID |
| PATCH | `/api/v1/permits/{permit_id}` | permits | Update a permit |
| POST | `/api/v1/permits/{permit_id}/review` | permits | Review a permit (approve/reject) - platform operators only |
| POST | `/api/v1/policy/applicability-rules` | policy-applicability-rules | Create an applicability rule (DRAFT state) |
| GET | `/api/v1/policy/applicability-rules` | policy-applicability-rules | List applicability rules |
| GET | `/api/v1/policy/applicability-rules/pending-review` | policy-applicability-rules | List rules awaiting human review |
| GET | `/api/v1/policy/applicability-rules/{rule_id}` | policy-applicability-rules | Get an applicability rule with its conditions |
| PATCH | `/api/v1/policy/applicability-rules/{rule_id}` | policy-applicability-rules | Update an applicability rule (DRAFT / EXTRACTION_PENDING only) |
| POST | `/api/v1/policy/applicability-rules/{rule_id}/conditions` | policy-applicability-rules | Replace all conditions of a rule (DRAFT / EXTRACTION_PENDING only) |
| GET | `/api/v1/policy/applicability-rules/{rule_id}/conditions` | policy-applicability-rules | List conditions of an applicability rule |
| POST | `/api/v1/policy/applicability-rules/{rule_id}/evaluate` | policy-applicability-rules | Evaluate a rule deterministically against a context |
| POST | `/api/v1/policy/applicability-rules/{rule_id}/review` | policy-applicability-rules | Review an applicability rule (approve / reject / review_required) |
| GET | `/api/v1/policy/applicability-rules/{rule_id}/reviews` | policy-applicability-rules | List review decisions for a rule |
| POST | `/api/v1/policy/applicability-rules/{rule_id}/transition` | policy-applicability-rules | Transition an applicability rule lifecycle state |
| POST | `/api/v1/policy/authorities` | policy-authorities | Register a regulatory authority |
| GET | `/api/v1/policy/authorities` | policy-authorities | List regulatory authorities |
| GET | `/api/v1/policy/authorities/{authority_id}` | policy-authorities | Get a regulatory authority |
| PATCH | `/api/v1/policy/authorities/{authority_id}` | policy-authorities | Update a regulatory authority |
| POST | `/api/v1/policy/change-intelligence` | policy-change-intelligence | Create a regulatory change event |
| GET | `/api/v1/policy/change-intelligence` | policy-change-intelligence | List change events |
| POST | `/api/v1/policy/change-intelligence/classify-impact` | policy-change-intelligence | Classify the impact of a regulatory change |
| GET | `/api/v1/policy/change-intelligence/{event_id}` | policy-change-intelligence | Get a change event |
| PATCH | `/api/v1/policy/change-intelligence/{event_id}` | policy-change-intelligence | Update a change event |
| POST | `/api/v1/policy/change-intelligence/{event_id}/review` | policy-change-intelligence | Review a change event (approve / reject / review_required) |
| POST | `/api/v1/policy/change-intelligence/{event_id}/should-reassess` | policy-change-intelligence | Check whether a change event should trigger reassessment |
| POST | `/api/v1/policy/clauses` | policy-clauses | Create a policy clause |
| GET | `/api/v1/policy/clauses` | policy-clauses | List policy clauses |
| POST | `/api/v1/policy/compliance-assessments` | policy-compliance-assessments | Create a compliance assessment |
| GET | `/api/v1/policy/compliance-assessments` | policy-compliance-assessments | List compliance assessments |
| POST | `/api/v1/policy/compliance-assessments/evaluate-obligations` | policy-compliance-assessments | Evaluate multiple obligations against a context |
| PATCH | `/api/v1/policy/compliance-assessments/evidence/{evidence_id}` | policy-compliance-assessments | Verify or reject evidence (reviewer only) |
| POST | `/api/v1/policy/compliance-assessments/findings/{finding_id}/evidence` | policy-compliance-assessments | Add evidence to a compliance finding |
| GET | `/api/v1/policy/compliance-assessments/findings/{finding_id}/evidence` | policy-compliance-assessments | List evidence for a finding |
| GET | `/api/v1/policy/compliance-assessments/{assessment_id}` | policy-compliance-assessments | Get a compliance assessment with findings |
| PATCH | `/api/v1/policy/compliance-assessments/{assessment_id}` | policy-compliance-assessments | Update a compliance assessment |
| GET | `/api/v1/policy/compliance-assessments/{assessment_id}/findings` | policy-compliance-assessments | List findings for an assessment |
| POST | `/api/v1/policy/compliance-assessments/{assessment_id}/reassess` | policy-compliance-assessments | Reassess a compliance assessment (new immutable snapshot) |
| POST | `/api/v1/policy/compliance-assessments/{assessment_id}/review` | policy-compliance-assessments | Review an assessment (approve / reject / review_required) |
| GET | `/api/v1/policy/compliance-assessments/{assessment_id}/reviews` | policy-compliance-assessments | List review decisions for an assessment |
| POST | `/api/v1/policy/compliance-assessments/{assessment_id}/run` | policy-compliance-assessments | Run the deterministic assessment engine |
| GET | `/api/v1/policy/compliance-assessments/{assessment_id}/should-reassess` | policy-compliance-assessments | Check whether an assessment should be reassessed |
| POST | `/api/v1/policy/compliance-profiles/facility` | policy-compliance-profiles | Create a facility compliance profile |
| GET | `/api/v1/policy/compliance-profiles/facility` | policy-compliance-profiles | List facility compliance profiles |
| GET | `/api/v1/policy/compliance-profiles/facility/by-facility/{facility_id}` | policy-compliance-profiles | Get the compliance profile for a facility |
| GET | `/api/v1/policy/compliance-profiles/facility/{profile_id}` | policy-compliance-profiles | Get a facility compliance profile |
| PATCH | `/api/v1/policy/compliance-profiles/facility/{profile_id}` | policy-compliance-profiles | Update a facility compliance profile |
| DELETE | `/api/v1/policy/compliance-profiles/facility/{profile_id}` | policy-compliance-profiles | Delete a facility compliance profile |
| POST | `/api/v1/policy/compliance-profiles/facility/{profile_id}/obligations` | policy-compliance-profiles | Link obligations to a facility compliance profile |
| POST | `/api/v1/policy/compliance-profiles/organisation` | policy-compliance-profiles | Create an organisation compliance profile |
| GET | `/api/v1/policy/compliance-profiles/organisation` | policy-compliance-profiles | List organisation compliance profiles |
| GET | `/api/v1/policy/compliance-profiles/organisation/{profile_id}` | policy-compliance-profiles | Get an organisation compliance profile |
| PATCH | `/api/v1/policy/compliance-profiles/organisation/{profile_id}` | policy-compliance-profiles | Update an organisation compliance profile |
| DELETE | `/api/v1/policy/compliance-profiles/organisation/{profile_id}` | policy-compliance-profiles | Delete an organisation compliance profile |
| POST | `/api/v1/policy/compliance-profiles/organisation/{profile_id}/obligations` | policy-compliance-profiles | Link obligations to an organisation compliance profile |
| POST | `/api/v1/policy/documents` | policy-documents | Register a policy document |
| GET | `/api/v1/policy/documents` | policy-documents | List policy documents |
| GET | `/api/v1/policy/documents/{document_id}` | policy-documents | Get a policy document |
| PATCH | `/api/v1/policy/documents/{document_id}` | policy-documents | Update a policy document |
| POST | `/api/v1/policy/documents/{document_id}/amendments` | policy-documents | Link an amendment / supersession relationship |
| POST | `/api/v1/policy/documents/{document_id}/versions` | policy-documents | Record a new policy document version |
| GET | `/api/v1/policy/exchange/dashboard` | policy-exchange-integration | Unified Policy Intelligence dashboard |
| POST | `/api/v1/policy/exchange/listings/{listing_id}/readiness` | policy-exchange-integration | Assess regulatory readiness for a listing before publication |
| POST | `/api/v1/policy/exchange/matches/{match_id}/regulatory-constraints` | policy-exchange-integration | Assess regulatory constraints for a match result |
| POST | `/api/v1/policy/exchange/orders/{order_id}/regulatory-context` | policy-exchange-integration | Connect regulatory assessments to commercial order lifecycle |
| POST | `/api/v1/policy/exchange/shipments/{shipment_id}/obligations` | policy-exchange-integration | Integrate applicable obligations into fulfilment |
| POST | `/api/v1/policy/extractions` | policy-extractions | Create a candidate policy extraction |
| GET | `/api/v1/policy/extractions` | policy-extractions | List policy extractions |
| GET | `/api/v1/policy/extractions/pending-review` | policy-extractions | List extractions awaiting human review |
| GET | `/api/v1/policy/extractions/{extraction_id}` | policy-extractions | Get a policy extraction |
| PATCH | `/api/v1/policy/extractions/{extraction_id}` | policy-extractions | Update a candidate extraction (reviewer corrections) |
| POST | `/api/v1/policy/extractions/{extraction_id}/promote` | policy-extractions | Promote an approved extraction to a verified policy clause |
| POST | `/api/v1/policy/extractions/{extraction_id}/review` | policy-extractions | Review a candidate extraction (approve / reject / review_required) |
| GET | `/api/v1/policy/extractions/{extraction_id}/reviews` | policy-extractions | List review decisions for an extraction |
| POST | `/api/v1/policy/ml/datasets` | policy-ml | Create a dataset version |
| GET | `/api/v1/policy/ml/datasets` | policy-ml | List dataset versions |
| POST | `/api/v1/policy/ml/embeddings/index` | policy-ml | Index embeddings for a clause |
| POST | `/api/v1/policy/ml/evaluations` | policy-ml | Create an evaluation result |
| GET | `/api/v1/policy/ml/evaluations` | policy-ml | List evaluation results |
| POST | `/api/v1/policy/ml/evaluations/{evaluation_id}/approve` | policy-ml | Approve / deprecate / retire an evaluation |
| POST | `/api/v1/policy/ml/models` | policy-ml | Register an ML model |
| GET | `/api/v1/policy/ml/models` | policy-ml | List ML models |
| GET | `/api/v1/policy/ml/models/{model_id}` | policy-ml | Get an ML model |
| PATCH | `/api/v1/policy/ml/models/{model_id}` | policy-ml | Update an ML model |
| POST | `/api/v1/policy/ml/models/{model_id}/approve` | policy-ml | Approve / deprecate / retire an ML model |
| POST | `/api/v1/policy/ml/rag` | policy-ml | Regulatory RAG assistant |
| GET | `/api/v1/policy/ml/retrieval-queries` | policy-ml | List retrieval query history |
| POST | `/api/v1/policy/ml/retrieve` | policy-ml | Hybrid retrieval over verified regulatory content |
| POST | `/api/v1/policy/obligations` | policy-obligations | Create a policy obligation (DRAFT state) |
| GET | `/api/v1/policy/obligations` | policy-obligations | List policy obligations |
| GET | `/api/v1/policy/obligations/pending-review` | policy-obligations | List obligations awaiting human review |
| GET | `/api/v1/policy/obligations/{obligation_id}` | policy-obligations | Get a policy obligation |
| PATCH | `/api/v1/policy/obligations/{obligation_id}` | policy-obligations | Update a policy obligation (DRAFT / EXTRACTION_PENDING only) |
| POST | `/api/v1/policy/obligations/{obligation_id}/review` | policy-obligations | Review an obligation (approve / reject / review_required) |
| GET | `/api/v1/policy/obligations/{obligation_id}/reviews` | policy-obligations | List review decisions for an obligation |
| POST | `/api/v1/policy/obligations/{obligation_id}/transition` | policy-obligations | Transition an obligation lifecycle state |
| POST | `/api/v1/policy/sources` | policy-sources | Register a regulatory source |
| GET | `/api/v1/policy/sources` | policy-sources | List regulatory sources |
| GET | `/api/v1/policy/sources/{source_id}` | policy-sources | Get a regulatory source |
| PATCH | `/api/v1/policy/sources/{source_id}` | policy-sources | Update a regulatory source |
| GET | `/api/v1/prediction-records` | ml-intelligence-predictions | List prediction records |
| GET | `/api/v1/prediction-records/{record_id}` | ml-intelligence-predictions | Get a prediction record by ID |
| POST | `/api/v1/predictions/classify` | ml-intelligence-predictions | Classify a material using deterministic rules |
| POST | `/api/v1/predictions/classify/evaluate-transformer` | ml-intelligence-predictions | Evaluate transformer classification feasibility |
| POST | `/api/v1/predictions/property/predict` | ml-intelligence-predictions | Predict a material property value |
| POST | `/api/v1/predictions/property/train` | ml-intelligence-predictions | Train a property prediction model |
| POST | `/api/v1/quotes` | quotes | Request a quotation from an eligible supply listing |
| GET | `/api/v1/quotes` | quotes | List quote requests sent by the caller's organisation |
| GET | `/api/v1/quotes/inbox` | quotes | List quote requests received by the caller's organisation |
| GET | `/api/v1/quotes/{quote_request_id}` | quotes | Get a quote request (party to the request only) |
| POST | `/api/v1/quotes/{quote_request_id}/cancel` | quotes | Cancel a quote request |
| POST | `/api/v1/quotes/{quote_request_id}/offers` | quotes | Create an offer revision on a quote request (seller) |
| GET | `/api/v1/quotes/{quote_request_id}/offers` | quotes | List all offer revisions for a quote request |
| GET | `/api/v1/quotes/{quote_request_id}/offers/{offer_id}` | quotes | Get a single offer revision |
| POST | `/api/v1/quotes/{quote_request_id}/offers/{offer_id}/accept` | quotes | Accept a submitted offer: creates exactly one order |
| POST | `/api/v1/quotes/{quote_request_id}/offers/{offer_id}/counteroffer` | quotes | Issue revised offer terms as a new revision (seller) |
| POST | `/api/v1/quotes/{quote_request_id}/offers/{offer_id}/reject` | quotes | Reject a submitted offer (buyer) |
| POST | `/api/v1/quotes/{quote_request_id}/offers/{offer_id}/submit` | quotes | Submit an offer draft (DRAFT -> SUBMITTED) |
| POST | `/api/v1/quotes/{quote_request_id}/offers/{offer_id}/withdraw` | quotes | Withdraw a submitted offer (seller) |
| POST | `/api/v1/quotes/{quote_request_id}/submit` | quotes | Submit a draft quote request (DRAFT -> SUBMITTED) |
| GET | `/api/v1/recommendations/alternative-applications` | ml-resource-recovery | Get alternative applications for a material |
| POST | `/api/v1/recommendations/material-to-application` | ml-resource-recovery | Get material-to-application recommendations |
| GET | `/api/v1/recommendations/opportunities` | ml-resource-recovery | List resource recovery opportunities |
| GET | `/api/v1/recommendations/opportunities/{opportunity_id}` | ml-resource-recovery | Get a resource recovery opportunity by ID |
| POST | `/api/v1/recommendations/opportunities/{opportunity_id}/review` | ml-resource-recovery | Review a resource recovery recommendation |
| GET | `/api/v1/recommendations/processing-requirements` | ml-resource-recovery | List processing requirements |
| POST | `/api/v1/recommendations/processing-requirements` | ml-resource-recovery | Add a processing requirement |
| POST | `/api/v1/reports` | reports | Generate an assessment report PDF |
| GET | `/api/v1/reports` | reports | List assessment reports for the caller's organisation |
| POST | `/api/v1/reports/snapshots` | reports | Create an immutable point-in-time snapshot of a suitability assessment |
| GET | `/api/v1/reports/snapshots` | reports | List assessment snapshots for the caller's organisation |
| GET | `/api/v1/reports/snapshots/{snapshot_id}` | reports | Get an assessment snapshot by ID |
| GET | `/api/v1/reports/{report_id}` | reports | Get an assessment report by ID |
| PATCH | `/api/v1/reports/{report_id}` | reports | Update an assessment report (title only) |
| GET | `/api/v1/reports/{report_id}/download` | reports | Download the assessment report PDF |
| GET | `/api/v1/sessions` | sessions | List the current user's active refresh-token sessions |
| DELETE | `/api/v1/sessions` | sessions | Revoke all of the current user's sessions |
| DELETE | `/api/v1/sessions/{family_id}` | sessions | Revoke a single session (refresh-token family) |
| POST | `/api/v1/standards` | standards | Create a standard |
| GET | `/api/v1/standards` | standards | List standards visible to the caller's organisation |
| GET | `/api/v1/standards/clauses/{clause_id}` | standards | Get a standard clause by ID |
| GET | `/api/v1/standards/reference/governance-states` | standards | Supported governance states |
| GET | `/api/v1/standards/reference/verification-statuses` | standards | Supported verification statuses |
| GET | `/api/v1/standards/{standard_id}` | standards | Get a standard by ID |
| PATCH | `/api/v1/standards/{standard_id}` | standards | Update a standard |
| DELETE | `/api/v1/standards/{standard_id}` | standards | Delete a standard (and its editions and clauses) |
| GET | `/api/v1/standards/{standard_id}/editions` | standards | List editions of a standard |
| POST | `/api/v1/standards/{standard_id}/editions` | standards | Create an edition of a standard |
| GET | `/api/v1/standards/{standard_id}/editions/{edition_id}` | standards | Get an edition of a standard |
| PATCH | `/api/v1/standards/{standard_id}/editions/{edition_id}` | standards | Update an edition of a standard |
| GET | `/api/v1/standards/{standard_id}/editions/{edition_id}/clauses` | standards | List clauses of a standard edition |
| POST | `/api/v1/standards/{standard_id}/editions/{edition_id}/clauses` | standards | Create a clause in a standard edition |
| PATCH | `/api/v1/standards/{standard_id}/editions/{edition_id}/clauses/{clause_id}` | standards | Update a standard clause |
| POST | `/api/v1/standards/{standard_id}/editions/{edition_id}/review` | standards | Transition an edition through its governance lifecycle |
| POST | `/api/v1/standards/{standard_id}/review` | standards | Transition a standard through its governance lifecycle |
| GET | `/api/v1/users/me` | users | Return the current user's profile |
| PATCH | `/api/v1/users/me` | users | Update the current user's profile |
| GET | `/api/v1/verification/me` | verification | Get the caller's organisation verification status |
| GET | `/api/v1/verification/queue` | verification | List organisations awaiting verification review (platform operators only) |
| POST | `/api/v1/verification/submit` | verification | Submit the caller's organisation for verification |
| GET | `/api/v1/verification/{organisation_id}` | verification | Get an organisation's verification status (administrators only) |
| POST | `/api/v1/verification/{organisation_id}/review` | verification | Review (approve/reject) an organisation (platform operators only) |
| POST | `/api/v1/verification/{organisation_id}/start-review` | verification | Start reviewing a submitted organisation (platform operators only) |

## Production audit refresh (2026-12-28/29)

- Regenerated from live FastAPI app against disposable migrated database: **337 paths / 439 operations**.
- Method breakdown: **GET 209, POST 181, PATCH 40, DELETE 9**.
- Machine-readable operation list: `/private/var/folders/d9/2l__tx31251fjff54rhrt1bc0000gn/T/opencode/openapi-ops.json`.
- Live HTTP smoke on real uvicorn covered only `GET /api/v1/health`, `GET /api/v1/health/ready`, `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `GET /api/v1/users/me` (all PASS); the remaining operations are covered by pytest suites where present, not by an exhaustive staging matrix.
- See `docs/PRODUCTION_API_AUDIT.md`, `docs/PRODUCTION_API_TEST_MATRIX.md`, and `docs/PRODUCTION_READINESS_FINAL_REPORT.md` for status and gaps (including RLS/superuser failure and missing staging).
