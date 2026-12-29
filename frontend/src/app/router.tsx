import { lazy, Suspense } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { NotFoundPage } from '@/app/NotFoundPage';
import { AppShell } from '@/components/layout/AppShell';
import { LoadingState } from '@/components/common/LoadingState';
import { ProtectedRoute } from '@/features/auth/ProtectedRoute';
import { LoginPage } from '@/features/auth/LoginPage';
import { RegisterPage } from '@/features/auth/RegisterPage';

// Lazy-loaded workspaces & pages
const OverviewPage = lazy(() =>
  import('@/features/overview/OverviewPage').then((m) => ({ default: m.OverviewPage })),
);

// Materials Workspace (Phase 10 - new top-level route)
const MaterialsWorkspace = lazy(() =>
  import('@/features/materials/MaterialsWorkspace').then((m) => ({ default: m.MaterialsWorkspace })),
);
const MaterialsOverviewPage = lazy(() =>
  import('@/features/materials/MaterialsOverviewPage').then((m) => ({ default: m.MaterialsOverviewPage })),
);

// Compliance Workspace (Phase 10 - new top-level route)
const ComplianceWorkspace = lazy(() =>
  import('@/features/compliance/ComplianceWorkspace').then((m) => ({ default: m.ComplianceWorkspace })),
);
const ComplianceOverviewPage = lazy(() =>
  import('@/features/compliance/ComplianceOverviewPage').then((m) => ({ default: m.ComplianceOverviewPage })),
);

// Intelligence (Phase 9)
const IntelligenceWorkspace = lazy(() =>
  import('@/features/intelligence/IntelligenceWorkspace').then((m) => ({ default: m.IntelligenceWorkspace })),
);
const IntelligenceOverviewPage = lazy(() =>
  import('@/features/intelligence/IntelligenceOverviewPage').then((m) => ({ default: m.IntelligenceOverviewPage })),
);
const MaterialQualityPage = lazy(() =>
  import('@/features/intelligence/MaterialQualityPage').then((m) => ({ default: m.MaterialQualityPage })),
);
const SupplyDemandForecastPage = lazy(() =>
  import('@/features/intelligence/SupplyDemandForecastPage').then((m) => ({ default: m.SupplyDemandForecastPage })),
);
const ResourceRecoveryPage = lazy(() =>
  import('@/features/intelligence/ResourceRecoveryPage').then((m) => ({ default: m.ResourceRecoveryPage })),
);
const PredictiveExchangePage = lazy(() =>
  import('@/features/intelligence/PredictiveExchangePage').then((m) => ({ default: m.PredictiveExchangePage })),
);
const ModelGovernancePage = lazy(() =>
  import('@/features/intelligence/ModelGovernancePage').then((m) => ({ default: m.ModelGovernancePage })),
);

// Material Detail (with contextual quality tab)
const MaterialDetailPage = lazy(() =>
  import('@/features/intelligence/MaterialDetailPage').then((m) => ({ default: m.MaterialDetailPage })),
);

// Resources pages (used in Materials workspace)
const DocumentLibraryPage = lazy(() =>
  import('@/features/resources/DocumentLibraryPage').then((m) => ({ default: m.DocumentLibraryPage })),
);
const MaterialLibraryPage = lazy(() =>
  import('@/features/resources/MaterialLibraryPage').then((m) => ({ default: m.MaterialLibraryPage })),
);
const PropertyLibraryPage = lazy(() =>
  import('@/features/resources/PropertyLibraryPage').then((m) => ({ default: m.PropertyLibraryPage })),
);
const EvidenceLibraryPage = lazy(() =>
  import('@/features/resources/EvidenceLibraryPage').then((m) => ({ default: m.EvidenceLibraryPage })),
);
const EvidenceReviewPage = lazy(() =>
  import('@/features/resources/EvidenceReviewPage').then((m) => ({ default: m.EvidenceReviewPage })),
);
const MaterialExplorerPage = lazy(() =>
  import('@/features/material-intelligence/MaterialExplorerPage').then((m) => ({ default: m.MaterialExplorerPage })),
);
const MaterialAliasManagerPage = lazy(() =>
  import('@/features/material-intelligence/MaterialAliasManager').then((m) => ({ default: m.MaterialAliasManager })),
);

// Assessment pages (used in Materials workspace)
const AssessmentsWorkspace = lazy(() =>
  import('@/features/assessments/AssessmentsWorkspace').then((m) => ({ default: m.AssessmentsWorkspace })),
);
const NewAssessmentPage = lazy(() =>
  import('@/features/assessments/NewAssessmentPage').then((m) => ({ default: m.NewAssessmentPage })),
);
const AssessmentHistoryPage = lazy(() =>
  import('@/features/assessments/AssessmentHistoryPage').then((m) => ({ default: m.AssessmentHistoryPage })),
);
const AssessmentReportsPage = lazy(() =>
  import('@/features/assessments/AssessmentReportsPage').then((m) => ({ default: m.AssessmentReportsPage })),
);
const ApplicationsPage = lazy(() =>
  import('@/features/assessments/ApplicationsPage').then((m) => ({ default: m.ApplicationsPage })),
);
const MultiApplicationComparisonPage = lazy(() =>
  import('@/features/assessments/MultiApplicationComparisonPage').then((m) => ({ default: m.MultiApplicationComparisonPage })),
);
const AssessmentSnapshotsPage = lazy(() =>
  import('@/features/assessments/AssessmentSnapshotsPage').then((m) => ({ default: m.AssessmentSnapshotsPage })),
);
const RequirementVersionsPage = lazy(() =>
  import('@/features/application-suitability/RequirementVersionsPage').then((m) => ({ default: m.RequirementVersionsPage })),
);

// Standards pages (used in Compliance workspace)
const StandardsWorkspace = lazy(() =>
  import('@/features/standards/StandardsWorkspace').then((m) => ({ default: m.StandardsWorkspace })),
);
const StandardsLibraryPage = lazy(() =>
  import('@/features/standards/StandardsLibraryPage').then((m) => ({ default: m.StandardsLibraryPage })),
);
const StandardsReviewQueuePage = lazy(() =>
  import('@/features/standards/StandardsReviewQueuePage').then((m) => ({ default: m.StandardsReviewQueuePage })),
);
const StandardDetailPage = lazy(() =>
  import('@/features/standards/StandardDetailPage').then((m) => ({ default: m.StandardDetailPage })),
);
const StandardsCreatePage = lazy(() =>
  import('@/features/standards/StandardsCreatePage').then((m) => ({ default: m.StandardsCreatePage })),
);

// Policy pages (used in Compliance workspace)
const RegulatorySourceExplorerPage = lazy(() =>
  import('@/features/policy/RegulatorySourceExplorerPage').then((m) => ({ default: m.RegulatorySourceExplorerPage })),
);
const PolicyDocumentsPage = lazy(() =>
  import('@/features/policy/PolicyDocumentsPage').then((m) => ({ default: m.PolicyDocumentsPage })),
);
const DocumentReviewWorkspacePage = lazy(() =>
  import('@/features/policy/DocumentReviewWorkspacePage').then((m) => ({ default: m.DocumentReviewWorkspacePage })),
);
const ObligationExplorerPage = lazy(() =>
  import('@/features/policy/ObligationExplorerPage').then((m) => ({ default: m.ObligationExplorerPage })),
);
const ObligationDetailPage = lazy(() =>
  import('@/features/policy/ObligationDetailPage').then((m) => ({ default: m.ObligationDetailPage })),
);
const ApplicabilityRulesPage = lazy(() =>
  import('@/features/policy/ApplicabilityRulesPage').then((m) => ({ default: m.ApplicabilityRulesPage })),
);
const ComplianceAssessmentPage = lazy(() =>
  import('@/features/policy/ComplianceAssessmentPage').then((m) => ({ default: m.ComplianceAssessmentPage })),
);
const ComplianceProfilesPage = lazy(() =>
  import('@/features/policy/ComplianceProfilesPage').then((m) => ({ default: m.ComplianceProfilesPage })),
);
const RegulatorySearchPage = lazy(() =>
  import('@/features/policy/RegulatorySearchPage').then((m) => ({ default: m.RegulatorySearchPage })),
);
const AIRegulatoryAssistantPage = lazy(() =>
  import('@/features/policy/AIRegulatoryAssistantPage').then((m) => ({ default: m.AIRegulatoryAssistantPage })),
);
const RegulatoryChangeDashboardPage = lazy(() =>
  import('@/features/policy/RegulatoryChangeDashboardPage').then((m) => ({ default: m.RegulatoryChangeDashboardPage })),
);

// Transactions & Logistics
const TransactionsWorkspace = lazy(() =>
  import('@/features/transactions/TransactionsWorkspace').then((m) => ({ default: m.TransactionsWorkspace })),
);

// Exchange Opportunities
const OpportunitiesPage = lazy(() =>
  import('@/features/listings/OpportunitiesPage').then((m) => ({ default: m.OpportunitiesPage })),
);
const OpportunityDetailPage = lazy(() =>
  import('@/features/listings/OpportunityDetailPage').then((m) => ({ default: m.OpportunityDetailPage })),
);

const NetworkWorkspace = lazy(() =>
  import('@/features/network/NetworkWorkspace').then((m) => ({ default: m.NetworkWorkspace })),
);
const NetworkOverviewPage = lazy(() =>
  import('@/features/network/NetworkOverviewPage').then((m) => ({ default: m.NetworkOverviewPage })),
);
const FacilitiesPage = lazy(() =>
  import('@/features/network/FacilitiesPage').then((m) => ({ default: m.FacilitiesPage })),
);
const FacilityDetailPage = lazy(() =>
  import('@/features/network/FacilityDetailPage').then((m) => ({ default: m.FacilityDetailPage })),
);
const ProcessesPage = lazy(() =>
  import('@/features/network/ProcessesPage').then((m) => ({ default: m.ProcessesPage })),
);
const ProcessDetailPage = lazy(() =>
  import('@/features/network/ProcessDetailPage').then((m) => ({ default: m.ProcessDetailPage })),
);
const ResourceFlowsPage = lazy(() =>
  import('@/features/network/ResourceFlowsPage').then((m) => ({ default: m.ResourceFlowsPage })),
);
const GraphExplorerPage = lazy(() =>
  import('@/features/network/GraphExplorerPage').then((m) => ({ default: m.GraphExplorerPage })),
);

const ExchangeWorkspace = lazy(() =>
  import('@/features/listings/ExchangeWorkspace').then((m) => ({ default: m.ExchangeWorkspace })),
);
const SupplyListingExplorerPage = lazy(() =>
  import('@/features/listings/SupplyListingExplorerPage').then((m) => ({ default: m.SupplyListingExplorerPage })),
);
const CreateSupplyListingPage = lazy(() =>
  import('@/features/listings/CreateSupplyListingPage').then((m) => ({ default: m.CreateSupplyListingPage })),
);
const SupplyListingDetailsPage = lazy(() =>
  import('@/features/listings/SupplyListingDetailsPage').then((m) => ({ default: m.SupplyListingDetailsPage })),
);
const EditSupplyListingPage = lazy(() =>
  import('@/features/listings/EditSupplyListingPage').then((m) => ({ default: m.EditSupplyListingPage })),
);
const DemandExplorerPage = lazy(() =>
  import('@/features/listings/DemandExplorerPage').then((m) => ({ default: m.DemandExplorerPage })),
);
const CreateDemandListingPage = lazy(() =>
  import('@/features/listings/CreateDemandListingPage').then((m) => ({ default: m.CreateDemandListingPage })),
);
const DemandDetailsPage = lazy(() =>
  import('@/features/listings/DemandDetailsPage').then((m) => ({ default: m.DemandDetailsPage })),
);
const MyListingsPage = lazy(() =>
  import('@/features/listings/MyListingsPage').then((m) => ({ default: m.MyListingsPage })),
);
const ListingReviewQueuePage = lazy(() =>
  import('@/features/listings/ListingReviewQueuePage').then((m) => ({ default: m.ListingReviewQueuePage })),
);

const MatchDashboardPage = lazy(() =>
  import('@/features/matching/MatchDashboardPage').then((m) => ({ default: m.MatchDashboardPage })),
);
const MatchRecommendedPage = lazy(() =>
  import('@/features/matching/RecommendedMatchesPage').then((m) => ({ default: m.RecommendedMatchesPage })),
);
const MatchRunPage = lazy(() =>
  import('@/features/matching/MatchRunPage').then((m) => ({ default: m.MatchRunPage })),
);
const MatchDetailsPage = lazy(() =>
  import('@/features/matching/MatchDetailsPage').then((m) => ({ default: m.MatchDetailsPage })),
);
const MatchComparisonPage = lazy(() =>
  import('@/features/matching/MatchComparisonPage').then((m) => ({ default: m.MatchComparisonPage })),
);
const MatchHistoryPage = lazy(() =>
  import('@/features/matching/MatchHistoryPage').then((m) => ({ default: m.MatchHistoryPage })),
);

const FulfilmentWorkspace = lazy(() =>
  import('@/features/fulfilment/FulfilmentWorkspace').then((m) => ({ default: m.FulfilmentWorkspace })),
);
const ShipmentDashboardPage = lazy(() =>
  import('@/features/fulfilment/ShipmentDashboardPage').then((m) => ({ default: m.ShipmentDashboardPage })),
);
const ShipmentDetailsPage = lazy(() =>
  import('@/features/fulfilment/ShipmentDetailsPage').then((m) => ({ default: m.ShipmentDetailsPage })),
);
const LoadDetailsPage = lazy(() =>
  import('@/features/fulfilment/LoadDetailsPage').then((m) => ({ default: m.LoadDetailsPage })),
);
const CustodyTimelinePage = lazy(() =>
  import('@/features/fulfilment/CustodyTimelinePage').then((m) => ({ default: m.CustodyTimelinePage })),
);
const WeightComparisonPage = lazy(() =>
  import('@/features/fulfilment/WeightComparisonPage').then((m) => ({ default: m.WeightComparisonPage })),
);
const DocumentInspectorPage = lazy(() =>
  import('@/features/fulfilment/DocumentInspectorPage').then((m) => ({ default: m.DocumentInspectorPage })),
);
const DeliveryConfirmationPage = lazy(() =>
  import('@/features/fulfilment/DeliveryConfirmationPage').then((m) => ({ default: m.DeliveryConfirmationPage })),
);
const DisputeCentrePage = lazy(() =>
  import('@/features/fulfilment/DisputeCentrePage').then((m) => ({ default: m.DisputeCentrePage })),
);
const FulfilmentMapPage = lazy(() =>
  import('@/features/fulfilment/FulfilmentMapPage').then((m) => ({ default: m.FulfilmentMapPage })),
);

// Phase 5: Commercial transaction lifecycle
const CommercialWorkspace = lazy(() =>
  import('@/features/commercial/CommercialWorkspace').then((m) => ({ default: m.CommercialWorkspace })),
);
const QuoteRequestInboxPage = lazy(() =>
  import('@/features/commercial/QuoteRequestInboxPage').then((m) => ({ default: m.QuoteRequestInboxPage })),
);
const SentQuoteRequestsPage = lazy(() =>
  import('@/features/commercial/SentQuoteRequestsPage').then((m) => ({ default: m.SentQuoteRequestsPage })),
);
const NewQuoteRequestPage = lazy(() =>
  import('@/features/commercial/NewQuoteRequestPage').then((m) => ({ default: m.NewQuoteRequestPage })),
);
const OfferComposerPage = lazy(() =>
  import('@/features/commercial/OfferComposerPage').then((m) => ({ default: m.OfferComposerPage })),
);
const NegotiationHistoryPage = lazy(() =>
  import('@/features/commercial/NegotiationHistoryPage').then((m) => ({ default: m.NegotiationHistoryPage })),
);
const OfferComparisonPage = lazy(() =>
  import('@/features/commercial/OfferComparisonPage').then((m) => ({ default: m.OfferComparisonPage })),
);
const OrderDashboardPage = lazy(() =>
  import('@/features/commercial/OrderDashboardPage').then((m) => ({ default: m.OrderDashboardPage })),
);
const OrderDetailsPage = lazy(() =>
  import('@/features/commercial/OrderDetailsPage').then((m) => ({ default: m.OrderDetailsPage })),
);
const CommercialTermsPage = lazy(() =>
  import('@/features/commercial/CommercialTermsPage').then((m) => ({ default: m.CommercialTermsPage })),
);
const OrderActivityTimelinePage = lazy(() =>
  import('@/features/commercial/OrderActivityTimelinePage').then((m) => ({ default: m.OrderActivityTimelinePage })),
);
const NotificationsPage = lazy(() =>
  import('@/features/commercial/NotificationsPage').then((m) => ({ default: m.NotificationsPage })),
);

const AdministrationWorkspace = lazy(() =>
  import('@/features/administration/AdministrationWorkspace').then((m) => ({ default: m.AdministrationWorkspace })),
);
const OrganisationSettingsPage = lazy(() =>
  import('@/features/administration/OrganisationSettingsPage').then((m) => ({ default: m.OrganisationSettingsPage })),
);
const UsersRolesPage = lazy(() =>
  import('@/features/administration/UsersRolesPage').then((m) => ({ default: m.UsersRolesPage })),
);
const AuditTrailPage = lazy(() =>
  import('@/features/administration/AuditTrailPage').then((m) => ({ default: m.AuditTrailPage })),
);
const SystemHealthPage = lazy(() =>
  import('@/features/administration/SystemHealthPage').then((m) => ({ default: m.SystemHealthPage })),
);
const MembershipDirectoryPage = lazy(() =>
  import('@/features/administration/MembershipDirectoryPage').then((m) => ({ default: m.MembershipDirectoryPage })),
);
const InvitationsPage = lazy(() =>
  import('@/features/administration/InvitationsPage').then((m) => ({ default: m.InvitationsPage })),
);
const VerificationQueuePage = lazy(() =>
  import('@/features/administration/VerificationQueuePage').then((m) => ({ default: m.VerificationQueuePage })),
);
const PermitDirectoryPage = lazy(() =>
  import('@/features/administration/PermitDirectoryPage').then((m) => ({ default: m.PermitDirectoryPage })),
);
const EvidenceAccessPage = lazy(() =>
  import('@/features/administration/EvidenceAccessPage').then((m) => ({ default: m.EvidenceAccessPage })),
);
const SettingsPage = lazy(() =>
  import('@/features/settings/SettingsPage').then((m) => ({ default: m.SettingsPage })),
);

function RouteFallback() {
  return <LoadingState label="Loading workspace…" className="py-16" />;
}

export function AppRoutes() {
  return (
    <Suspense fallback={<RouteFallback />}>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        {/* Legacy route redirects */}
        <Route path="/" element={<Navigate to="/overview" replace />} />
        <Route path="/material-intelligence" element={<Navigate to="/materials/explorer" replace />} />
        <Route path="/application-suitability" element={<Navigate to="/materials/assessments/new" replace />} />
        <Route path="/compatibility" element={<Navigate to="/materials/assessments/new" replace />} />
        <Route path="/knowledge-graph" element={<Navigate to="/network/graph" replace />} />
        <Route path="/reports" element={<Navigate to="/materials/assessments/reports" replace />} />
        <Route path="/settings" element={<Navigate to="/account" replace />} />
        <Route path="/transformation" element={<Navigate to="/network/summary" replace />} />
        <Route path="/optimisation" element={<Navigate to="/network/summary" replace />} />
        <Route path="/digital-twin" element={<Navigate to="/network/summary" replace />} />
        <Route path="/passports" element={<Navigate to="/materials/evidence" replace />} />

        {/* Legacy internal route redirects - maintain /resources and /policy for existing links */}
        <Route path="/resources" element={<Navigate to="/materials" replace />} />
        <Route path="/resources/documents" element={<Navigate to="/materials/documents" replace />} />
        <Route path="/resources/materials" element={<Navigate to="/materials" replace />} />
        <Route path="/resources/materials/explore" element={<Navigate to="/materials/explorer" replace />} />
        <Route path="/resources/properties" element={<Navigate to="/materials/properties" replace />} />
        <Route path="/resources/evidence" element={<Navigate to="/materials/evidence" replace />} />
        <Route path="/policy" element={<Navigate to="/compliance/obligations" replace />} />
        <Route path="/policy/*" element={<Navigate to="/compliance/obligations" replace />} />
        <Route path="/standards" element={<Navigate to="/compliance/standards" replace />} />
        <Route path="/standards/*" element={<Navigate to="/compliance/standards" replace />} />
        <Route path="/assessments" element={<Navigate to="/materials/assessments" replace />} />
        <Route path="/assessments/*" element={<Navigate to="/materials/assessments" replace />} />
        <Route path="/matches" element={<Navigate to="/exchange/opportunities" replace />} />
        <Route path="/matches/*" element={<Navigate to="/exchange/opportunities" replace />} />

        <Route element={<ProtectedRoute />}>
          <Route element={<AppShell />}>
            {/* 1. Overview */}
            <Route index path="overview" element={<OverviewPage />} />

            {/* Account settings (from profile menu) */}
            <Route path="account" element={<SettingsPage />} />

            {/* 2. MATERIALS - New top-level workspace */}
            <Route path="materials" element={<MaterialsWorkspace />}>
              <Route index element={<MaterialsOverviewPage />} />
              {/* Documents */}
              <Route path="documents" element={<DocumentLibraryPage />} />
              <Route path="documents/:documentId/review" element={<EvidenceReviewPage />} />
              {/* Material Library & Explorer */}
              <Route path="library" element={<MaterialLibraryPage />} />
              <Route path="explorer" element={<MaterialExplorerPage />} />
              <Route path=":materialId" element={<MaterialDetailPage />} />
              <Route path="aliases" element={<MaterialAliasManagerPage />} />
              <Route path="aliases/:conceptId" element={<MaterialAliasManagerPage />} />
              {/* Properties */}
              <Route path="properties" element={<PropertyLibraryPage />} />
              {/* Evidence */}
              <Route path="evidence" element={<EvidenceLibraryPage />} />
              {/* Assessments under materials */}
              <Route path="assessments" element={<AssessmentsWorkspace />}>
                <Route index element={<Navigate to="/materials/assessments/new" replace />} />
                <Route path="new" element={<NewAssessmentPage />} />
                <Route path="history" element={<AssessmentHistoryPage />} />
                <Route path="reports" element={<AssessmentReportsPage />} />
                <Route path="applications" element={<ApplicationsPage />} />
                <Route path="compare-multi" element={<MultiApplicationComparisonPage />} />
                <Route path="snapshots" element={<AssessmentSnapshotsPage />} />
                <Route path="snapshots/:assessmentId" element={<AssessmentSnapshotsPage />} />
                <Route path="applications/:applicationId/requirements/:requirementId/versions" element={<RequirementVersionsPage />} />
              </Route>
            </Route>

            {/* 3. COMPLIANCE - New top-level workspace combining standards + policy */}
            <Route path="compliance" element={<ComplianceWorkspace />}>
              <Route index element={<ComplianceOverviewPage />} />
              {/* Standards */}
              <Route path="standards" element={<StandardsWorkspace />}>
                <Route index element={<Navigate to="/compliance/standards/library" replace />} />
                <Route path="library" element={<StandardsLibraryPage />} />
                <Route path="review-queue" element={<StandardsReviewQueuePage />} />
                <Route path="new" element={<StandardsCreatePage />} />
                <Route path=":standardId" element={<StandardDetailPage />} />
              </Route>
              {/* Regulatory Sources & Policy */}
              <Route path="sources" element={<RegulatorySourceExplorerPage />} />
              <Route path="documents" element={<PolicyDocumentsPage />} />
              <Route path="documents/new" element={<PolicyDocumentsPage />} />
              <Route path="clauses" element={<DocumentReviewWorkspacePage />} />
              <Route path="extractions" element={<DocumentReviewWorkspacePage />} />
              <Route path="obligations" element={<ObligationExplorerPage />} />
              <Route path="obligations/new" element={<ObligationExplorerPage />} />
              <Route path="obligations/:id" element={<ObligationDetailPage />} />
              <Route path="applicability-rules" element={<ApplicabilityRulesPage />} />
              <Route path="applicability-rules/new" element={<ApplicabilityRulesPage />} />
              <Route path="applicability-rules/:ruleId" element={<ApplicabilityRulesPage />} />
              <Route path="profiles" element={<ComplianceProfilesPage />} />
              <Route path="profiles/organisation" element={<ComplianceProfilesPage />} />
              <Route path="profiles/facility" element={<ComplianceProfilesPage />} />
              <Route path="assessments" element={<ComplianceAssessmentPage />} />
              <Route path="assessments/new" element={<ComplianceAssessmentPage />} />
              <Route path="assessments/:id" element={<ComplianceAssessmentPage />} />
              <Route path="search" element={<RegulatorySearchPage />} />
              <Route path="assistant" element={<AIRegulatoryAssistantPage />} />
              <Route path="intelligence" element={<RegulatoryChangeDashboardPage />} />
            </Route>

            {/* 4. Intelligence (Phase 9) */}
            <Route path="intelligence" element={<IntelligenceWorkspace />}>
              <Route index element={<IntelligenceOverviewPage />} />
              <Route path="quality" element={<MaterialQualityPage />} />
              <Route path="quality/:materialId" element={<MaterialQualityPage />} />
              <Route path="forecasting" element={<SupplyDemandForecastPage />} />
              <Route path="recovery" element={<ResourceRecoveryPage />} />
              <Route path="predictive" element={<PredictiveExchangePage />} />
              <Route path="governance" element={<ModelGovernancePage />} />
            </Route>

            {/* 5. Network */}
            <Route path="network" element={<NetworkWorkspace />}>
              <Route index element={<Navigate to="/network/summary" replace />} />
              <Route path="summary" element={<NetworkOverviewPage />} />
              <Route path="overview" element={<Navigate to="/network/summary" replace />} />
              <Route path="facilities" element={<FacilitiesPage />} />
              <Route path="facilities/:facilityId" element={<FacilityDetailPage />} />
              <Route path="processes" element={<ProcessesPage />} />
              <Route path="processes/:processId" element={<ProcessDetailPage />} />
              <Route path="flows" element={<ResourceFlowsPage />} />
              <Route path="resource-flows" element={<Navigate to="/network/flows" replace />} />
              <Route path="graph" element={<GraphExplorerPage />} />
            </Route>

            {/* 7. Exchange */}
            <Route path="exchange" element={<ExchangeWorkspace />}>
              <Route index element={<Navigate to="/exchange/listings" replace />} />
              <Route path="listings" element={<SupplyListingExplorerPage />} />
              <Route path="listings/create" element={<CreateSupplyListingPage />} />
              <Route path="listings/:listingId" element={<SupplyListingDetailsPage />} />
              <Route path="listings/:listingId/edit" element={<EditSupplyListingPage />} />
              <Route path="demand" element={<DemandExplorerPage />} />
              <Route path="demand/create" element={<CreateDemandListingPage />} />
              <Route path="demand/:listingId" element={<DemandDetailsPage />} />
              <Route path="my-listings" element={<MyListingsPage />} />
              <Route path="review-queue" element={<ListingReviewQueuePage />} />
              <Route path="opportunities" element={<OpportunitiesPage />} />
              <Route path="opportunities/:id" element={<OpportunityDetailPage />} />
            </Route>

            {/* Transactions & Logistics */}
            <Route path="transactions" element={<TransactionsWorkspace />}>
              <Route index element={<Navigate to="/transactions/quotes/inbox" replace />} />
              {/* Quotes (reuse commercial pages) */}
              <Route path="quotes/inbox" element={<QuoteRequestInboxPage />} />
              <Route path="quotes/sent" element={<SentQuoteRequestsPage />} />
              <Route path="quotes/new" element={<NewQuoteRequestPage />} />
              <Route path="quotes/:quoteRequestId/negotiation" element={<NegotiationHistoryPage />} />
              <Route path="quotes/:quoteRequestId/compare" element={<OfferComparisonPage />} />
              <Route path="quotes/:quoteRequestId/offers/new" element={<OfferComposerPage />} />
              {/* Orders (reuse commercial pages) */}
              <Route path="orders" element={<OrderDashboardPage />} />
              <Route path="orders/:orderId" element={<OrderDetailsPage />} />
              <Route path="orders/:orderId/terms" element={<CommercialTermsPage />} />
              <Route path="orders/:orderId/activity" element={<OrderActivityTimelinePage />} />
              {/* Shipments (reuse fulfilment pages) */}
              <Route path="shipments" element={<ShipmentDashboardPage />} />
              <Route path="shipments/create" element={<ShipmentDashboardPage />} />
              <Route path="shipments/:shipmentId" element={<ShipmentDetailsPage />} />
              <Route path="shipments/:shipmentId/loads/:loadId" element={<LoadDetailsPage />} />
              {/* Custody, delivery, disputes */}
              <Route path="custody-timeline" element={<CustodyTimelinePage />} />
              <Route path="weight-comparison" element={<WeightComparisonPage />} />
              <Route path="documents" element={<DocumentInspectorPage />} />
              <Route path="delivery-confirmation" element={<DeliveryConfirmationPage />} />
              <Route path="disputes" element={<DisputeCentrePage />} />
              <Route path="notifications" element={<NotificationsPage />} />
            </Route>

            {/* 6. Matching */}
            <Route path="matches" element={<MatchDashboardPage />}>
              <Route index element={<MatchDashboardPage />} />
              <Route path="recommended" element={<MatchRecommendedPage />} />
              <Route path="compare" element={<MatchComparisonPage />} />
              <Route path="history" element={<MatchHistoryPage />} />
              <Route path="runs/:runId" element={<MatchRunPage />} />
              <Route path="results/:resultId" element={<MatchDetailsPage />} />
            </Route>

            {/* 9. Commercial transactions */}
            <Route path="commercial" element={<CommercialWorkspace />}>
              <Route index element={<Navigate to="/commercial/quotes/inbox" replace />} />
              <Route path="quotes/inbox" element={<QuoteRequestInboxPage />} />
              <Route path="quotes/sent" element={<SentQuoteRequestsPage />} />
              <Route path="quotes/new" element={<NewQuoteRequestPage />} />
              <Route path="quotes/:quoteRequestId/negotiation" element={<NegotiationHistoryPage />} />
              <Route path="quotes/:quoteRequestId/compare" element={<OfferComparisonPage />} />
              <Route path="quotes/:quoteRequestId/offers/new" element={<OfferComposerPage />} />
              <Route path="orders" element={<OrderDashboardPage />} />
              <Route path="orders/:orderId" element={<OrderDetailsPage />} />
              <Route path="orders/:orderId/terms" element={<CommercialTermsPage />} />
              <Route path="orders/:orderId/activity" element={<OrderActivityTimelinePage />} />
              <Route path="notifications" element={<NotificationsPage />} />
            </Route>

            {/* Fulfilment */}
            <Route path="fulfilment" element={<FulfilmentWorkspace />}>
              <Route index element={<ShipmentDashboardPage />} />
              <Route path="shipments" element={<ShipmentDashboardPage />} />
              <Route path="shipments/create" element={<ShipmentDashboardPage />} />
              <Route path="shipments/:shipmentId" element={<ShipmentDetailsPage />} />
              <Route path="shipments/:shipmentId/loads/:loadId" element={<LoadDetailsPage />} />
              <Route path="custody-timeline" element={<CustodyTimelinePage />} />
              <Route path="weight-comparison" element={<WeightComparisonPage />} />
              <Route path="documents" element={<DocumentInspectorPage />} />
              <Route path="delivery-confirmation" element={<DeliveryConfirmationPage />} />
              <Route path="disputes" element={<DisputeCentrePage />} />
              <Route path="map" element={<FulfilmentMapPage />} />
            </Route>

            {/* 8. Administration */}
            <Route path="administration" element={<AdministrationWorkspace />}>
              <Route index element={<OrganisationSettingsPage />} />
              <Route path="users" element={<UsersRolesPage />} />
              <Route path="audit" element={<AuditTrailPage />} />
              <Route path="health" element={<SystemHealthPage />} />
              <Route path="system" element={<Navigate to="/administration/health" replace />} />
              <Route path="memberships" element={<MembershipDirectoryPage />} />
              <Route path="invitations" element={<InvitationsPage />} />
              <Route path="verification" element={<VerificationQueuePage />} />
              <Route path="permits" element={<PermitDirectoryPage />} />
              <Route path="evidence-access" element={<EvidenceAccessPage />} />
            </Route>

            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Route>
      </Routes>
    </Suspense>
  );
}

export function AppRouter() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
