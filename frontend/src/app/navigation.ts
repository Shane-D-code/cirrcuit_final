import {
  LayoutDashboard,
  Layers,
  Shield,
  Network,
  TrendingUp,
  Truck,
  BarChart3,
  type LucideIcon,
} from 'lucide-react';

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  description: string;
}

export interface NavSection {
  key: string;
  label: string;
  route: string;
  icon: LucideIcon;
  /** Section accent colour from the circuit palette, used for active states. */
  color: 'sage' | 'pink' | 'cyan' | 'amber' | 'dusty-blue' | 'terracotta';
  allowedRoles?: Array<'ADMIN' | 'ANALYST' | 'OPERATOR' | 'VIEWER'>;
  items: NavItem[];
}

/**
 * CIRCUIT primary navigation sections — Simplified editorial structure.
 */
export const NAV_SECTIONS: NavSection[] = [
  {
    key: 'overview',
    label: 'Overview',
    route: '/overview',
    icon: LayoutDashboard,
    color: 'sage',
    items: [
      {
        to: '/overview',
        label: 'Overview',
        icon: LayoutDashboard,
        description: 'Platform metrics, pending actions, alerts and recent activity.',
      },
    ],
  },
  {
    key: 'materials',
    label: 'Materials',
    route: '/materials',
    icon: Layers,
    color: 'sage',
    items: [
      {
        to: '/materials/explorer',
        label: 'Material Explorer',
        icon: Layers,
        description: 'Search, browse and explore canonical material identities.',
      },
    ],
  },
  {
    key: 'compliance',
    label: 'Compliance',
    route: '/compliance',
    icon: Shield,
    color: 'amber',
    allowedRoles: ['ADMIN', 'ANALYST', 'OPERATOR'],
    items: [
      {
        to: '/compliance/standards',
        label: 'Standards',
        icon: Shield,
        description: 'Governing standards, editions and clause requirements.',
      },
    ],
  },
  {
    key: 'network',
    label: 'Network',
    route: '/network',
    icon: Network,
    color: 'dusty-blue',
    items: [
      {
        to: '/network/summary',
        label: 'Network',
        icon: Network,
        description: 'Facilities, processes, materials and resource opportunities.',
      },
    ],
  },
  {
    key: 'exchange',
    label: 'Exchange',
    route: '/exchange',
    icon: TrendingUp,
    color: 'pink',
    items: [
      {
        to: '/exchange/opportunities',
        label: 'Exchange',
        icon: TrendingUp,
        description: 'Supply-demand opportunities with predictive ranking.',
      },
    ],
  },
  {
    key: 'transactions',
    label: 'Transactions',
    route: '/transactions',
    icon: Truck,
    color: 'amber',
    allowedRoles: ['ADMIN', 'ANALYST', 'OPERATOR'],
    items: [
      {
        to: '/transactions/quotes/inbox',
        label: 'Transactions',
        icon: Truck,
        description: 'Quotes, orders, shipments and logistics.',
      },
    ],
  },
  {
    key: 'intelligence',
    label: 'Intelligence',
    route: '/intelligence',
    icon: BarChart3,
    color: 'cyan',
    allowedRoles: ['ADMIN', 'ANALYST'],
    items: [
      {
        to: '/intelligence',
        label: 'Intelligence',
        icon: BarChart3,
        description: 'Quality, forecasting, recovery and predictive intelligence.',
      },
    ],
  },
];

export const NAV_ITEMS: NavItem[] = NAV_SECTIONS.flatMap((section) => section.items);

export function getSectionKey(pathname: string): string | undefined {
  // Direct path matching first
  for (const section of NAV_SECTIONS) {
    if (pathname === section.route || pathname.startsWith(section.route + '/')) {
      return section.key;
    }
  }

  // Handle legacy route mappings for backwards compatibility
  if (pathname.startsWith('/resources')) {
    return 'materials';
  }
  if (pathname.startsWith('/policy') || pathname.startsWith('/standards') || pathname.startsWith('/assessments')) {
    // /standards and /policy now part of compliance
    return 'compliance';
  }
  if (pathname.startsWith('/commercial') || pathname.startsWith('/fulfilment')) {
    return 'transactions';
  }
  if (pathname.startsWith('/matches')) {
    return 'exchange';
  }

  return undefined;
}

export function getNavItem(pathname: string): NavItem | undefined {
  return NAV_ITEMS.find((item) => item.to === pathname);
}

/**
 * Legacy route redirects so existing links keep working.
 */
export const LEGACY_ROUTE_REDIRECTS: Record<string, string> = {
  '/': '/overview',
  '/material-intelligence': '/materials/library',
  '/application-suitability': '/materials/explorer',
  '/compatibility': '/materials/explorer',
  '/knowledge-graph': '/network/graph',
  '/reports': '/materials/explorer',
  '/settings': '/account',
  '/standards/editions': '/compliance/standards/library',
  '/network/overview': '/network/summary',
  '/network/resource-flows': '/network/flows',
  '/administration/system': '/administration/health',
  '/transformation': '/network/summary',
  '/optimisation': '/network/summary',
  '/digital-twin': '/network/summary',
  '/passports': '/materials/evidence',
  // Section restructure redirects
  '/standards': '/compliance/standards',
  '/policy': '/compliance/obligations',
  '/matches': '/exchange/opportunities',
  '/commercial': '/transactions/quotes/inbox',
  '/fulfilment': '/transactions/shipments',
  '/assessments': '/materials/explorer',
  '/resources/documents': '/materials/documents',
  '/resources/materials': '/materials/library',
  '/resources/materials/explore': '/materials/explorer',
  '/resources/properties': '/materials/properties',
  '/resources/evidence': '/materials/evidence',
};
