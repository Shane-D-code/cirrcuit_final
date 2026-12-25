import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { NotFoundPage } from '@/app/NotFoundPage';
import { AppShell } from '@/components/layout/AppShell';
import { ProtectedRoute } from '@/features/auth/ProtectedRoute';
import { LoginPage } from '@/features/auth/LoginPage';
import { RegisterPage } from '@/features/auth/RegisterPage';
import { ApplicationSuitabilityPage } from '@/features/application-suitability/ApplicationSuitabilityPage';
import { CompatibilityPage } from '@/features/compatibility/CompatibilityPage';
import { DigitalTwinPage } from '@/features/digital-twin/DigitalTwinPage';
import { KnowledgeGraphPage } from '@/features/knowledge-graph/KnowledgeGraphPage';
import { MaterialIntelligencePage } from '@/features/material-intelligence/MaterialIntelligencePage';
import { OptimisationPage } from '@/features/optimisation/OptimisationPage';
import { OverviewPage } from '@/features/overview/OverviewPage';
import { PassportsPage } from '@/features/passports/PassportsPage';
import { ReportsPage } from '@/features/reports/ReportsPage';
import { ResourcesPage } from '@/features/resources/ResourcesPage';
import { SettingsPage } from '@/features/settings/SettingsPage';
import { TransformationPage } from '@/features/transformation/TransformationPage';

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route index element={<OverviewPage />} />
          <Route path="resources" element={<ResourcesPage />} />
          <Route path="material-intelligence" element={<MaterialIntelligencePage />} />
          <Route path="knowledge-graph" element={<KnowledgeGraphPage />} />
          <Route path="application-suitability" element={<ApplicationSuitabilityPage />} />
          <Route path="compatibility" element={<CompatibilityPage />} />
          <Route path="transformation" element={<TransformationPage />} />
          <Route path="optimisation" element={<OptimisationPage />} />
          <Route path="digital-twin" element={<DigitalTwinPage />} />
          <Route path="passports" element={<PassportsPage />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Route>
    </Routes>
  );
}

export function AppRouter() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}
