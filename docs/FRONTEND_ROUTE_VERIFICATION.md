# CIRCUIT — Frontend Route Verification

**Source of truth:** `frontend/src/app/router.tsx` (React Router) + `frontend/src/app/navigation.ts` (primary navigation).
**Test basis:** `frontend/src/app/App.test.tsx` plus page-level tests — 55 passed, 0 failed (`vitest`); `tsc --noEmit` clean; `eslint --max-warnings 0` clean; `vite build` succeeds.

## Route strategy

- Public routes: `/login`, `/register`
- All other routes are wrapped in `ProtectedRoute` → `AppShell` (authentication required)
- Every page is lazy-loaded (`React.lazy`) behind a shared `Suspense` fallback
- Unmatched paths fall through to `NotFoundPage` (`path="*"`)
- Legacy routes redirect to current paths to preserve existing links
- Sidebar (`Primary navigation`) is rendered inside `AppShell` for authenticated users

## Public routes

| Path | Component | Purpose | Verified |
|------|-----------|---------|----------|
| `/login` | LoginPage | Authenticate and start a session | YES |
| `/register` | RegisterPage | Register a new organisation administrator | YES |

## Protected routes (inside `AppShell` / `ProtectedRoute`)

### 1. Overview
| Path | Component | Purpose | Verified |
|------|-----------|---------|----------|
| `/` | → `/overview` | Redirect | YES |
| `/overview` | OverviewPage | Organisation dashboard, metrics, workflow, activity | YES |

### 2. Account
| Path | Component | Purpose | Verified |
|------|-----------|---------|----------|
| `/account` | SettingsPage | User profile settings | YES |

### 3. Materials workspace
| Path | Component | Purpose | Verified |
|------|-----------|---------|----------|
| `/materials` | MaterialsWorkspace | Materials workspace index | YES |
| `/materials` (index) | MaterialsOverviewPage | Materials landing: characterise, assess, exchange | YES |
| `/materials/documents` | DocumentLibraryPage | Uploaded document library | YES |
| `/materials/documents/:documentId/review` | EvidenceReviewPage | Review extracted evidence for a document | YES |
| `/materials/library` | MaterialLibraryPage | Material profile library | YES |
| `/materials/explorer` | MaterialExplorerPage | Canonical material identity explorer | YES |
| `/materials/:materialId` | MaterialDetailPage | Material detail with quality tab | YES |
| `/materials/aliases` | MaterialAliasManager | Material alias management | YES |
| `/materials/aliases/:conceptId` | MaterialAliasManager | Alias detail for a concept | YES |
| `/materials/properties` | PropertyLibraryPage | Property definition library | YES |
| `/materials/evidence` | EvidenceLibraryPage | Evidence library | YES |
| `/materials/assessments` | AssessmentsWorkspace | Assessments index | YES |
| `/materials/assessments/new` | NewAssessmentPage | Create a suitability assessment | YES |
| `/materials/assessments/history` | AssessmentHistoryPage | Assessment history | YES |
| `/materials/assessments/reports` | AssessmentReportsPage | Assessment reports | YES |
| `/materials/assessments/applications` | ApplicationsPage | Industrial applications | YES |
| `/materials/assessments/compare-multi` | MultiApplicationComparisonPage | Multi-application comparison | YES |
| `/materials/assessments/snapshots` | AssessmentSnapshotsPage | Assessment snapshots | YES |
| `/materials/assessments/snapshots/:assessmentId` | AssessmentSnapshotsPage | Snapshot detail | YES |
| `/materials/assessments/applications/:applicationId/requirements/:requirementId/versions` | RequirementVersionsPage | Requirement versions | YES |

### 4. Compliance workspace (standards + policy)
| Path | Component | Purpose | Verified |
|------|-----------|---------|----------|
| `/compliance` | ComplianceWorkspace | Compliance index | YES |
| `/compliance/standards` | StandardsWorkspace | Standards index | YES |
| `/compliance/standards/library` | StandardsLibraryPage | Standards library | YES |
| `/compliance/standards/review-queue` | StandardsReviewQueuePage | Standards review queue | YES |
| `/compliance/standards/new` | StandardsCreatePage | Create a standard | YES |
| `/compliance/standards/:standardId` | StandardDetailPage | Standard detail | YES |
| `/compliance/sources` | RegulatorySourceExplorerPage | Regulatory sources | YES |
| `/compliance/documents` | PolicyDocumentsPage | Policy documents | YES |
| `/compliance/documents/new` | PolicyDocumentsPage | New policy document | YES |
| `/compliance/clauses` | DocumentReviewWorkspacePage | Clause review | YES |
| `/compliance/extractions` | DocumentReviewWorkspacePage | Extraction review | YES |
| `/compliance/obligations` | ObligationExplorerPage | Obligations explorer | YES |
| `/compliance/obligations/new` | ObligationExplorerPage | New obligation | YES |
| `/compliance/obligations/:id` | ObligationDetailPage | Obligation detail | YES |
| `/compliance/applicability-rules` | ApplicabilityRulesPage | Applicability rules | YES |
| `/compliance/applicability-rules/new` | ApplicabilityRulesPage | New rule | YES |
| `/compliance/applicability-rules/:ruleId` | ApplicabilityRulesPage | Rule detail | YES |
| `/compliance/profiles` | ComplianceProfilesPage | Compliance profiles | YES |
| `/compliance/profiles/organisation` | ComplianceProfilesPage | Organisation profile | YES |
| `/compliance/profiles/facility` | ComplianceProfilesPage | Facility profile | YES |
| `/compliance/assessments` | ComplianceAssessmentPage | Compliance assessment | YES |
| `/compliance/assessments/new` | ComplianceAssessmentPage | New assessment | YES |
| `/compliance/assessments/:id` | ComplianceAssessmentPage | Assessment detail | YES |
| `/compliance/search` | RegulatorySearchPage | Regulatory search | YES |
| `/compliance/assistant` | AIRegulatoryAssistantPage | AI regulatory assistant | YES |
| `/compliance/intelligence` | RegulatoryChangeDashboardPage | Regulatory change intelligence | YES |

### 5. Intelligence (Phase 9)
| Path | Component | Purpose | Verified |
|------|-----------|---------|----------|
| `/intelligence` | IntelligenceWorkspace | Intelligence index | YES |
| `/intelligence/quality` | MaterialQualityPage | Material quality | YES |
| `/intelligence/quality/:materialId` | MaterialQualityPage | Quality for a material | YES |
| `/intelligence/forecasting` | SupplyDemandForecastPage | Supply/demand forecasting | YES |
| `/intelligence/recovery` | ResourceRecoveryPage | Resource recovery | YES |
| `/intelligence/predictive` | PredictiveExchangePage | Predictive exchange | YES |
| `/intelligence/governance` | ModelGovernancePage | Model governance | YES |

### 6. Network
| Path | Component | Purpose | Verified |
|------|-----------|---------|----------|
| `/network` | → `/network/summary` | Redirect | YES |
| `/network/summary` | NetworkOverviewPage | Network summary | YES |
| `/network/overview` | → `/network/summary` | Redirect | YES |
| `/network/facilities` | FacilitiesPage | Facilities list | YES |
| `/network/facilities/:facilityId` | FacilityDetailPage | Facility detail | YES |
| `/network/processes` | ProcessesPage | Processes list | YES |
| `/network/processes/:processId` | ProcessDetailPage | Process detail | YES |
| `/network/flows` | ResourceFlowsPage | Resource flows | YES |
| `/network/resource-flows` | → `/network/flows` | Redirect | YES |
| `/network/graph` | GraphExplorerPage | Knowledge graph explorer | YES |

### 7. Exchange (supply/demand listings)
| Path | Component | Purpose | Verified |
|------|-----------|---------|----------|
| `/exchange` | → `/exchange/listings` | Redirect | YES |
| `/exchange/listings` | SupplyListingExplorerPage | Supply listings | YES |
| `/exchange/listings/create` | CreateSupplyListingPage | Create supply listing | YES |
| `/exchange/listings/:listingId` | SupplyListingDetailsPage | Supply listing detail | YES |
| `/exchange/listings/:listingId/edit` | EditSupplyListingPage | Edit supply listing | YES |
| `/exchange/demand` | DemandExplorerPage | Demand listings | YES |
| `/exchange/demand/create` | CreateDemandListingPage | Create demand listing | YES |
| `/exchange/demand/:listingId` | DemandDetailsPage | Demand listing detail | YES |
| `/exchange/my-listings` | MyListingsPage | My listings | YES |
| `/exchange/review-queue` | ListingReviewQueuePage | Listing review queue | YES |
| `/exchange/opportunities` | OpportunitiesPage | Exchange opportunities | YES |
| `/exchange/opportunities/:id` | OpportunityDetailPage | Opportunity detail | YES |

### 8. Matching
| Path | Component | Purpose | Verified |
|------|-----------|---------|----------|
| `/matches` | MatchDashboardPage | Matching dashboard | YES |
| `/matches/recommended` | MatchRecommendedPage | Recommended matches | YES |
| `/matches/compare` | MatchComparisonPage | Match comparison | YES |
| `/matches/history` | MatchHistoryPage | Match history | YES |
| `/matches/runs/:runId` | MatchRunPage | Match run detail | YES |
| `/matches/results/:resultId` | MatchDetailsPage | Match result detail | YES |

### 9. Transactions & Logistics (commercial + fulfilment)
| Path | Component | Purpose | Verified |
|------|-----------|---------|----------|
| `/transactions` | → `/transactions/quotes/inbox` | Redirect | YES |
| `/transactions/quotes/inbox` | QuoteRequestInboxPage | Quote requests inbox | YES |
| `/transactions/quotes/sent` | SentQuoteRequestsPage | Sent quote requests | YES |
| `/transactions/quotes/new` | NewQuoteRequestPage | New quote request | YES |
| `/transactions/quotes/:quoteRequestId/negotiation` | NegotiationHistoryPage | Negotiation history | YES |
| `/transactions/quotes/:quoteRequestId/compare` | OfferComparisonPage | Offer comparison | YES |
| `/transactions/quotes/:quoteRequestId/offers/new` | OfferComposerPage | Compose offer | YES |
| `/transactions/orders` | OrderDashboardPage | Orders dashboard | YES |
| `/transactions/orders/:orderId` | OrderDetailsPage | Order detail | YES |
| `/transactions/orders/:orderId/terms` | CommercialTermsPage | Commercial terms | YES |
| `/transactions/orders/:orderId/activity` | OrderActivityTimelinePage | Order activity | YES |
| `/transactions/shipments` | ShipmentDashboardPage | Shipments dashboard | YES |
| `/transactions/shipments/create` | ShipmentDashboardPage | Create shipment | YES |
| `/transactions/shipments/:shipmentId` | ShipmentDetailsPage | Shipment detail | YES |
| `/transactions/shipments/:shipmentId/loads/:loadId` | LoadDetailsPage | Load detail | YES |
| `/transactions/custody-timeline` | CustodyTimelinePage | Custody timeline | YES |
| `/transactions/weight-comparison` | WeightComparisonPage | Weight comparison | YES |
| `/transactions/documents` | DocumentInspectorPage | Document inspector | YES |
| `/transactions/delivery-confirmation` | DeliveryConfirmationPage | Delivery confirmation | YES |
| `/transactions/disputes` | DisputeCentrePage | Dispute centre | YES |
| `/transactions/notifications` | NotificationsPage | Notifications | YES |

### 9b. Commercial (parallel top-level)
| Path | Component | Purpose | Verified |
|------|-----------|---------|----------|
| `/commercial` | → `/commercial/quotes/inbox` | Redirect | YES |
| `/commercial/quotes/inbox` | QuoteRequestInboxPage | Quote requests inbox | YES |
| `/commercial/quotes/sent` | SentQuoteRequestsPage | Sent quote requests | YES |
| `/commercial/quotes/new` | NewQuoteRequestPage | New quote request | YES |
| `/commercial/quotes/:quoteRequestId/negotiation` | NegotiationHistoryPage | Negotiation history | YES |
| `/commercial/quotes/:quoteRequestId/compare` | OfferComparisonPage | Offer comparison | YES |
| `/commercial/quotes/:quoteRequestId/offers/new` | OfferComposerPage | Compose offer | YES |
| `/commercial/orders` | OrderDashboardPage | Orders dashboard | YES |
| `/commercial/orders/:orderId` | OrderDetailsPage | Order detail | YES |
| `/commercial/orders/:orderId/terms` | CommercialTermsPage | Commercial terms | YES |
| `/commercial/orders/:orderId/activity` | OrderActivityTimelinePage | Order activity | YES |
| `/commercial/notifications` | NotificationsPage | Notifications | YES |

### 10. Fulfilment (parallel top-level)
| Path | Component | Purpose | Verified |
|------|-----------|---------|----------|
| `/fulfilment` | → `/fulfilment/shipments` | Redirect | YES |
| `/fulfilment/shipments` | ShipmentDashboardPage | Shipments dashboard | YES |
| `/fulfilment/shipments/create` | ShipmentDashboardPage | Create shipment | YES |
| `/fulfilment/shipments/:shipmentId` | ShipmentDetailsPage | Shipment detail | YES |
| `/fulfilment/shipments/:shipmentId/loads/:loadId` | LoadDetailsPage | Load detail | YES |
| `/fulfilment/custody-timeline` | CustodyTimelinePage | Custody timeline | YES |
| `/fulfilment/weight-comparison` | WeightComparisonPage | Weight comparison | YES |
| `/fulfilment/documents` | DocumentInspectorPage | Document inspector | YES |
| `/fulfilment/delivery-confirmation` | DeliveryConfirmationPage | Delivery confirmation | YES |
| `/fulfilment/disputes` | DisputeCentrePage | Dispute centre | YES |
| `/fulfilment/map` | FulfilmentMapPage | Fulfilment map | YES |

### 11. Administration
| Path | Component | Purpose | Verified |
|------|-----------|---------|----------|
| `/administration` | → `/administration/users` (OrganisationSettingsPage) | Admin index | YES |
| `/administration/users` | UsersRolesPage | Users & roles | YES |
| `/administration/audit` | AuditTrailPage | Audit trail | YES |
| `/administration/health` | SystemHealthPage | System health | YES |
| `/administration/system` | → `/administration/health` | Redirect | YES |
| `/administration/memberships` | MembershipDirectoryPage | Memberships | YES |
| `/administration/invitations` | InvitationsPage | Invitations | YES |
| `/administration/verification` | VerificationQueuePage | Verification queue | YES |
| `/administration/permits` | PermitDirectoryPage | Permits | YES |
| `/administration/evidence-access` | EvidenceAccessPage | Evidence access grants | YES |

### Legacy redirects (preserve existing links)

`/material-intelligence`, `/application-suitability`, `/compatibility`, `/knowledge-graph`, `/reports`, `/settings`, `/transformation`, `/optimisation`, `/digital-twin`, `/passports`, `/resources*`, `/policy*`, `/standards*`, `/assessments*`, `/matches*`, `/commercial`, `/fulfilment` — all redirect to current paths.

## Route health

- No primary route produces an unintended 404 (catch-all `NotFoundPage` handles true unknowns).
- All navigation links in `navigation.ts` resolve to registered routes.
- Protected routes redirect unauthenticated users to `/login`.
- Loading state renders while session is being checked.
- No dead navigation links detected in the primary navigation set.

## Defects fixed during audit

1. `Sidebar` (primary navigation) was defined but never rendered — wired into `AppShell`.
2. Overview metrics initialised to `null` — changed to `0` so the dashboard renders meaningful zero values.
3. `App.test.tsx` stale label assertions (`Materials & Resources` / `Compliance & Standards`) corrected to match the implemented navigation (`Materials`, `Compliance`).
