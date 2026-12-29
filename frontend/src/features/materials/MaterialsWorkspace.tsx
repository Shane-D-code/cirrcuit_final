import { Outlet, useLocation } from 'react-router-dom';
import { WorkspaceNav } from '@/components/workspace/WorkspaceNav';
import {
  Layers,
  FileText,
  Microscope,
  ListTree,
  Shield,
} from 'lucide-react';

const NAV_ITEMS = [
  {
    to: '/materials',
    label: 'Materials',
    icon: Layers,
    description: 'Material library and explorer',
  },
  {
    to: '/materials/documents',
    label: 'Documents',
    icon: FileText,
    description: 'Technical documents and evidence sources',
  },
  {
    to: '/materials/properties',
    label: 'Properties',
    icon: ListTree,
    description: 'Property definitions and metadata',
  },
  {
    to: '/materials/evidence',
    label: 'Evidence',
    icon: Shield,
    description: 'Evidence library and review queue',
  },
  {
    to: '/materials/assessments',
    label: 'Assessments',
    icon: Microscope,
    description: 'Suitability assessments and reports',
  },
];

export function MaterialsWorkspace() {
  const location = useLocation();
  
  // Don't show sub-navigation on the overview page
  const showNav = location.pathname !== '/materials';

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
