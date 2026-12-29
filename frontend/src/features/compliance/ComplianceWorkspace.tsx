import { Outlet, useLocation } from 'react-router-dom';
import { WorkspaceNav } from '@/components/workspace/WorkspaceNav';
import {
  Shield,
  FileText,
  BookOpen,
  CheckSquare,
  AlertTriangle,
  TrendingUp,
} from 'lucide-react';

const NAV_ITEMS = [
  {
    to: '/compliance',
    label: 'Overview',
    icon: Shield,
    description: 'Compliance overview and dashboard',
  },
  {
    to: '/compliance/standards',
    label: 'Standards',
    icon: BookOpen,
    description: 'Standards library and editions',
  },
  {
    to: '/compliance/obligations',
    label: 'Obligations',
    icon: CheckSquare,
    description: 'Regulatory obligations and requirements',
  },
  {
    to: '/compliance/sources',
    label: 'Sources',
    icon: FileText,
    description: 'Regulatory sources and documents',
  },
  {
    to: '/compliance/assessments',
    label: 'Assessments',
    icon: AlertTriangle,
    description: 'Compliance assessment results',
  },
  {
    to: '/compliance/intelligence',
    label: 'Intelligence',
    icon: TrendingUp,
    description: 'Regulatory change monitoring',
  },
];

export function ComplianceWorkspace() {
  const location = useLocation();
  
  // Don't show sub-navigation on the overview page
  const showNav = location.pathname !== '/compliance';

  return (
    <div className="space-y-6">
      {showNav && (
        <WorkspaceNav
          items={NAV_ITEMS}
          currentPath={location.pathname}
        />
      )}
      <Outlet />
    </div>
  );
}
