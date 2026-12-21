import {
  BarChart3,
  Cpu,
  FileCheck2,
  FlaskConical,
  LayoutDashboard,
  Layers,
  Network,
  RefreshCw,
  Settings,
  type LucideIcon,
} from 'lucide-react';

export interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  description: string;
}

export interface NavSection {
  label: string;
  items: NavItem[];
}

export const NAV_SECTIONS: NavSection[] = [
  {
    label: 'Intelligence',
    items: [
      {
        to: '/',
        label: 'Overview',
        icon: LayoutDashboard,
        description: 'Platform status and industrial symbiosis workflow.',
      },
      {
        to: '/resources',
        label: 'Resource Discovery',
        icon: Layers,
        description: 'Industrial resource registry and material characterisation.',
      },
      {
        to: '/compatibility',
        label: 'Compatibility',
        icon: FlaskConical,
        description: 'ECHO-Match scientific compatibility assessment.',
      },
      {
        to: '/transformation',
        label: 'Transformation',
        icon: RefreshCw,
        description: 'PATHFINDER treatment and transformation pathways.',
      },
      {
        to: '/optimisation',
        label: 'Network Optimisation',
        icon: Network,
        description: 'SYNERGY-OPT transport and resource allocation.',
      },
      {
        to: '/digital-twin',
        label: 'Digital Twin',
        icon: Cpu,
        description: 'Industrial exchange simulation environment.',
      },
      {
        to: '/passports',
        label: 'Material Passports',
        icon: FileCheck2,
        description: 'Traceability and chain-of-custody records.',
      },
    ],
  },
  {
    label: 'Workspace',
    items: [
      {
        to: '/reports',
        label: 'Reports',
        icon: BarChart3,
        description: 'Decision-ready reporting and exports.',
      },
      {
        to: '/settings',
        label: 'Settings',
        icon: Settings,
        description: 'Account and organisation configuration.',
      },
    ],
  },
];

export const NAV_ITEMS: NavItem[] = NAV_SECTIONS.flatMap((section) => section.items);

export function getNavItem(pathname: string): NavItem | undefined {
  return NAV_ITEMS.find((item) => item.to === pathname);
}
