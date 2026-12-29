# CIRCUIT RC3 — Frontend Route Inventory

**Status:** Verified against the current React Router configuration in `frontend/src/app/router.tsx`.
**Framework:** React 19, React Router v7, Vite, strict TypeScript.
**Verification method:** Direct inspection of `router.tsx` route declarations, lazy-loaded component imports, `ProtectedRoute` wrapper, public routes, and legacy redirects.

## Routing model

- Router: `<BrowserRouter>` wrapping `<AppRoutes />`.
- A global `<Suspense fallback={<RouteFallback />}` boundary wraps all routes; lazy-loaded workspaces/pages render a `LoadingState` while fetching.
- Route protection: all application routes are nested under `<Route element={<ProtectedRoute />}>`, which requires an authenticated session. Public routes (`/login`, `/register`) are outside `ProtectedRoute`.
- Layout: protected routes render inside `<AppShell />` (sidebar, header, navigation).
- Legacy redirects: several historical paths (`/material-intelligence`, `/reports`, `/knowledge-graph`, `/resources/*`, `/policy/*`, `/standards/*`, `/assessments/*`, `/matches/*`, etc.) redirect to current routes via `<Navigate replace />`.
- Root `/` redirects to `/overview`.

## Route categories

- **Public routes:** `/login`, `/register`.
- **Protected routes:** everything under `ProtectedRoute`/`AppShell` (overview, account, materials, compliance, intelligence, network, exchange, matches, transactions, commercial, fulfilment, administration, plus nested workspaces).
- **Lazy-loaded workspaces/pages:** all feature modules are lazy-loaded with `lazy()` + `Suspense`.

## Protected route inventory

| Route path | Component (lazy-loaded) | Workspace | Protection | Notes |
|---|---|---|---|---|
| `/overview` (index) | `OverviewPage` | Overview | Protected | Dashboard index |
| `/account` | `SettingsPage` | Account | Protected | User profile settings |
| `/materials` | `MaterialsWorkspace` (index → `MaterialsOverviewPage`) | Materials | Protected | Materials top-level workspace |
| `/materials/documents` | `DocumentLibraryPage` | Materials | Protected | Document library |
| `/materials/documents/:documentId/review` | `EvidenceReviewPage` | Materials | Protected | Evidence review for a document |
| `/materials/library` | `MaterialLibraryPage` | Materials | Protected | Material library |
| `/materials/explorer` | `MaterialExplorerPage` | Materials | Protected | Material explorer |
| `/materials/:materialId` | `MaterialDetailPage` | Materials | Protected | Material detail |
| `/materials/aliases` | `MaterialAliasManagerPage` | Materials | Protected | Material alias manager |
| `/materials/aliases/:conceptId` | `MaterialAliasManagerPage` | Materials | Protected | Material alias manager (concept) |
| `/materials/properties` | `PropertyLibraryPage` | Materials | Protected | Property library |
| `/materials/evidence` | `EvidenceLibraryPage` | Materials | Protected | Evidence library |
| `/materials/assessments` | `AssessmentsWorkspace` | Assessments | Protected | Assessments workspace |
| `/materials/assessments/new` | `NewAssessmentPage` | Assessments | Protected | New assessment |
| `/materials/assessments/history` | `AssessmentHistoryPage` | Assessments | Protected | Assessment history |
| `/materials/assessments/reports` | `AssessmentReportsPage` | Assessments | Protected | Assessment reports |
| `/materials/assessments/applications` | `ApplicationsPage` | Assessments | Protected | Applications |
| `/materials/assessments/compare-multi` | `MultiApplicationComparisonPage` | Assessments | Protected | Multi-application comparison |
| `/materials/assessments/snapshots` | `AssessmentSnapshotsPage` | Assessments | Protected | Assessment snapshots |
| `/materials/assessments/snapshots/:assessmentId` | `AssessmentSnapshotsPage` | Assessments | Protected | Snapshot detail |
| `/materials/assessments/applications/:applicationId/requirements/:requirementId/versions` | `RequirementVersionsPage` | Application suitability | Protected | Requirement versions |
| `/compliance` | `ComplianceWorkspace` (index → `ComplianceOverviewPage`) | Compliance | Protected | Compliance top-level workspace |
| `/compliance/standards/library` | `StandardsLibraryPage` | Standards | Protected | Standards library |
| `/compliance/standards/review-queue` | `StandardsReviewQueuePage` | Standards | Protected | Standards review queue |
| `/compliance/standards/new` | `StandardsCreatePage` | Standards | Protected | Create standard |
| `/compliance/standards/:standardId` | `StandardDetailPage` | Standards | Protected | Standard detail |
| `/compliance/sources` | `RegulatorySourceExplorerPage` | Policy | Protected | Regulatory source explorer |
| `/compliance/documents` | `PolicyDocumentsPage` | Policy | Protected | Policy documents |
| `/compliance/documents/new` | `PolicyDocumentsPage` | Policy | Protected | New policy document |
| `/compliance/clauses` | `DocumentReviewWorkspacePage` | Policy | Protected | Clause review |
| `/compliance/extractions` | `DocumentReviewWorkspacePage` | Policy | Protected | Extraction review |
| `/compliance/obligations` | `ObligationExplorerPage` | Policy | Protected | Obligation explorer |
| `/compliance/obligations/new` | `ObligationExplorerPage` | Policy | Protected | New obligation |
| `/compliance/obligations/:id` | `ObligationDetailPage` | Policy | Protected | Obligation detail |
| `/compliance/applicability-rules` | `ApplicabilityRulesPage` | Policy | Protected | Applicability rules |
| `/compliance/applicability-rules/new` | `ApplicabilityRulesPage` | Policy | Protected | New applicability rule |
| `/compliance/applicability-rules/:ruleId` | `ApplicabilityRulesPage` | Policy | Protected | Applicability rule detail |
| `/compliance/profiles` | `ComplianceProfilesPage` | Policy | Protected | Compliance profiles |
| `/compliance/profiles/organisation` | `ComplianceProfilesPage` | Policy | Protected | Organisation compliance profile |
| `/compliance/profiles/facility` | `ComplianceProfilesPage` | Policy | Protected | Facility compliance profile |
| `/compliance/assessments` | `ComplianceAssessmentPage` | Policy | Protected | Compliance assessments |
| `/compliance/assessments/new` | `ComplianceAssessmentPage` | Policy | Protected | New compliance assessment |
| `/compliance/assessments/:id` | `ComplianceAssessmentPage` | Policy | Protected | Compliance assessment detail |
| `/compliance/search` | `RegulatorySearchPage` | Policy | Protected | Regulatory search |
| `/compliance/assistant` | `AIRegulatoryAssistantPage` | Policy | Protected | AI regulatory assistant |
| `/compliance/intelligence` | `RegulatoryChangeDashboardPage` | Policy | Protected | Regulatory change dashboard |
| `/intelligence` | `IntelligenceWorkspace` (index → `IntelligenceOverviewPage`) | Intelligence | Protected | ML intelligence workspace |
| `/intelligence/quality` | `MaterialQualityPage` | Intelligence | Protected | Material quality |
| `/intelligence/quality/:materialId` | `MaterialQualityPage` | Intelligence | Protected | Material quality detail |
| `/intelligence/forecasting` | `SupplyDemandForecastPage` | Intelligence | Protected | Supply/demand forecasting |
| `/intelligence/recovery` | `ResourceRecoveryPage` | Intelligence | Protected | Resource recovery |
| `/intelligence/predictive` | `PredictiveExchangePage` | Intelligence | Protected | Predictive exchange |
| `/intelligence/governance` | `ModelGovernancePage` | Intelligence | Protected | Model governance |
| `/network/summary` (index) | `NetworkOverviewPage` | Network | Protected | Network overview |
| `/network/facilities` | `FacilitiesPage` | Network | Protected | Facilities |
| `/network/facilities/:facilityId` | `FacilityDetailPage` | Network | Protected | Facility detail |
| `/network/processes` | `ProcessesPage` | Network | Protected | Processes |
| `/network/processes/:processId` | `ProcessDetailPage` | Network | Protected | Process detail |
| `/network/flows` | `ResourceFlowsPage` | Network | Protected | Resource flows |
| `/network/graph` | `GraphExplorerPage` | Network | Protected | Graph explorer |
| `/exchange/listings` (index) | `SupplyListingExplorerPage` | Exchange | Protected | Supply listing explorer |
| `/exchange/listings/create` | `CreateSupplyListingPage` | Exchange | Protected | Create supply listing |
| `/exchange/listings/:listingId` | `SupplyListingDetailsPage` | Exchange | Protected | Supply listing details |
| `/exchange/listings/:listingId/edit` | `EditSupplyListingPage` | Exchange | Protected | Edit supply listing |
| `/exchange/demand` | `DemandExplorerPage` | Exchange | Protected | Demand explorer |
| `/exchange/demand/create` | `CreateDemandListingPage` | Exchange | Protected | Create demand listing |
| `/exchange/demand/:listingId` | `DemandDetailsPage` | Exchange | Protected | Demand details |
| `/exchange/my-listings` | `MyListingsPage` | Exchange | Protected | My listings |
| `/exchange/review-queue` | `ListingReviewQueuePage` | Exchange | Protected | Listing review queue |
| `/exchange/opportunities` | `OpportunitiesPage` | Exchange | Protected | Exchange opportunities |
| `/exchange/opportunities/:id` | `OpportunityDetailPage` | Exchange | Protected | Opportunity detail |
| `/transactions/quotes/inbox` (index) | `QuoteRequestInboxPage` | Transactions | Protected | Quote inbox |
| `/transactions/quotes/sent` | `SentQuoteRequestsPage` | Transactions | Protected | Sent quotes |
| `/transactions/quotes/new` | `NewQuoteRequestPage` | Transactions | Protected | New quote request |
| `/transactions/quotes/:quoteRequestId/negotiation` | `NegotiationHistoryPage` | Transactions | Protected | Negotiation history |
| `/transactions/quotes/:quoteRequestId/compare` | `OfferComparisonPage` | Transactions | Protected | Offer comparison |
| `/transactions/quotes/:quoteRequestId/offers/new` | `OfferComposerPage` | Transactions | Protected | Offer composer |
| `/transactions/orders` | `OrderDashboardPage` | Transactions | Protected | Order dashboard |
| `/transactions/orders/:orderId` | `OrderDetailsPage` | Transactions | Protected | Order details |
| `/transactions/orders/:orderId/terms` | `CommercialTermsPage` | Transactions | Protected | Commercial terms |
| `/transactions/orders/:orderId/activity` | `OrderActivityTimelinePage` | Transactions | Protected | Order activity timeline |
| `/transactions/shipments` | `ShipmentDashboardPage` | Transactions | Protected | Shipment dashboard |
| `/transactions/shipments/create` | `ShipmentDashboardPage` | Transactions | Protected | Create shipment |
| `/transactions/shipments/:shipmentId` | `ShipmentDetailsPage` | Transactions | Protected | Shipment details |
| `/transactions/shipments/:shipmentId/loads/:loadId` | `LoadDetailsPage` | Transactions | Protected | Load details |
| `/transactions/custody-timeline` | `CustodyTimelinePage` | Transactions | Protected | Custody timeline |
| `/transactions/weight-comparison` | `WeightComparisonPage` | Transactions | Protected | Weight comparison |
| `/transactions/documents` | `DocumentInspectorPage` | Transactions | Protected | Document inspector |
| `/transactions/delivery-confirmation` | `DeliveryConfirmationPage` | Transactions | Protected | Delivery confirmation |
| `/transactions/disputes` | `DisputeCentrePage` | Transactions | Protected | Dispute centre |
| `/transactions/notifications` | `NotificationsPage` | Transactions | Protected | Notifications |
| `/matches` (index) | `MatchDashboardPage` | Matching | Protected | Match dashboard |
| `/matches/recommended` | `RecommendedMatchesPage` | Matching | Protected | Recommended matches |
| `/matches/compare` | `MatchComparisonPage` | Matching | Protected | Match comparison |
| `/matches/history` | `MatchHistoryPage` | Matching | Protected | Match history |
| `/matches/runs/:runId` | `MatchRunPage` | Matching | Protected | Match run detail |
| `/matches/results/:resultId` | `MatchDetailsPage` | Matching | Protected | Match result detail |
| `/commercial` | `CommercialWorkspace` (index → quotes/inbox) | Commercial | Protected | Commercial transactions workspace |
| `/commercial/quotes/inbox` | `QuoteRequestInboxPage` | Commercial | Protected | Quote inbox |
| `/commercial/quotes/sent` | `SentQuoteRequestsPage` | Commercial | Protected | Sent quotes |
| `/commercial/quotes/new` | `NewQuoteRequestPage` | Commercial | Protected | New quote request |
| `/commercial/quotes/:quoteRequestId/negotiation` | `NegotiationHistoryPage` | Commercial | Protected | Negotiation history |
| `/commercial/quotes/:quoteRequestId/compare` | `OfferComparisonPage` | Commercial | Protected | Offer comparison |
| `/commercial/quotes/:quoteRequestId/offers/new` | `OfferComposerPage` | Commercial | Protected | Offer composer |
| `/commercial/orders` | `OrderDashboardPage` | Commercial | Protected | Order dashboard |
| `/commercial/orders/:orderId` | `OrderDetailsPage` | Commercial | Protected | Order details |
| `/commercial/orders/:orderId/terms` | `CommercialTermsPage` | Commercial | Protected | Commercial terms |
| `/commercial/orders/:orderId/activity` | `OrderActivityTimelinePage` | Commercial | Protected | Order activity timeline |
| `/commercial/notifications` | `NotificationsPage` | Commercial | Protected | Notifications |
| `/fulfilment` (index) | `ShipmentDashboardPage` | Fulfilment | Protected | Fulfilment workspace |
| `/fulfilment/shipments` | `ShipmentDashboardPage` | Fulfilment | Protected | Shipments |
| `/fulfilment/shipments/create` | `ShipmentDashboardPage` | Fulfilment | Protected | Create shipment |
| `/fulfilment/shipments/:shipmentId` | `ShipmentDetailsPage` | Fulfilment | Protected | Shipment details |
| `/fulfilment/shipments/:shipmentId/loads/:loadId` | `LoadDetailsPage` | Fulfilment | Protected | Load details |
| `/fulfilment/custody-timeline` | `CustodyTimelinePage` | Fulfilment | Protected | Custody timeline |
| `/fulfilment/weight-comparison` | `WeightComparisonPage` | Fulfilment | Protected | Weight comparison |
| `/fulfilment/documents` | `DocumentInspectorPage` | Fulfilment | Protected | Document inspector |
| `/fulfilment/delivery-confirmation` | `DeliveryConfirmationPage` | Fulfilment | Protected | Delivery confirmation |
| `/fulfilment/disputes` | `DisputeCentrePage` | Fulfilment | Protected | Dispute centre |
| `/fulfilment/map` | `FulfilmentMapPage` | Fulfilment | Protected | Fulfilment map |
| `/administration` (index) | `OrganisationSettingsPage` | Administration | Protected | Organisation settings |
| `/administration/users` | `UsersRolesPage` | Administration | Protected | Users & roles |
| `/administration/audit` | `AuditTrailPage` | Administration | Protected | Audit trail |
| `/administration/health` | `SystemHealthPage` | Administration | Protected | System health |
| `/administration/system` | (navigate → health) | Administration | Protected | Redirect to health |
| `/administration/memberships` | `MembershipDirectoryPage` | Administration | Protected | Membership directory |
| `/administration/invitations` | `InvitationsPage` | Administration | Protected | Invitations |
| `/administration/verification` | `VerificationQueuePage` | Administration | Protected | Verification queue |
| `/administration/permits` | `PermitDirectoryPage` | Administration | Protected | Permit directory |
| `/administration/evidence-access` | `EvidenceAccessPage` | Administration | Protected | Evidence access |
| `*` | `NotFoundPage` | — | Protected | 404 fallback |

### Public routes

| Route path | Component | Protection |
|---|---|---|
| `/login` | `LoginPage` | Public (no auth) |
| `/register` | `RegisterPage` | Public (no auth) |

### Legacy redirects (public path → target)

`/` → `/overview`; `/material-intelligence` → `/materials/explorer`; `/application-suitability` → `/materials/assessments/new`; `/compatibility` → `/materials/assessments/new`; `/knowledge-graph` → `/network/graph`; `/reports` → `/materials/assessments/reports`; `/settings` → `/account`; `/transformation` → `/network/summary`; `/optimisation` → `/network/summary`; `/digital-twin` → `/network/summary`; `/passports` → `/materials/evidence`; `/resources` → `/materials`; `/resources/documents` → `/materials/documents`; `/resources/materials` → `/materials`; `/resources/materials/explore` → `/materials/explorer`; `/resources/properties` → `/materials/properties`; `/resources/evidence` → `/materials/evidence`; `/policy` → `/compliance/obligations`; `/policy/*` → `/compliance/obligations`; `/standards` → `/compliance/standards`; `/standards/*` → `/compliance/standards`; `/assessments` → `/materials/assessments`; `/assessments/*` → `/materials/assessments`; `/matches` → `/exchange/opportunities`; `/matches/*` → `/exchange/opportunities`.

## Protected/public summary

| Category | Route count |
|---|---|
| Public routes (no auth) | 2 (`/login`, `/register`) |
| Protected routes (auth required) | ~110+ |
| Lazy-loaded workspaces/pages | ~110+ |
| Legacy redirects | ~19 |

## UI component states relevant to route testing

The following shared state components are rendered across routes and must be tested for loading/empty/error/permission/success states:

- `LoadingState`, `EmptyState`, `ErrorState`, `PermissionDeniedState`, `StatusBadge`
- `ConfirmationDialog`, `DataTable`, `FilterBar`, `FilterPanel`, `SearchBar`, `UploadZone`
- Workspace components: `WorkspaceNav`, `Breadcrumbs`, `PageHeader`, `ActivityTimeline`, `EvidenceCard`, `MetricCard`, `PropertyCard`

## Interaction surfaces requiring Playwright coverage

Per route category: authentication & logout, organisation registration & verification, membership & invitations, material creation/editing, document upload & extraction review, material intelligence, standards intelligence, regulatory compliance, listings, buyer & supplier workflows, matching, quotations, orders, logistics & fulfilment, notifications, reporting, ML dashboards, administrative workspaces. Each workflow must cover loading states, empty states, error states, permission-denied states, successful states, form validation, browser refresh, back navigation, mobile/desktop layouts, failed API requests, session expiry, and duplicate submissions.
