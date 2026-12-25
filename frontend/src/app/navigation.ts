import {
  ArrowRight,
  BarChart3,
  Building2,
  CheckCircle2,
  Cpu,
  FileCheck2,
  FlaskConical,
  LayoutDashboard,
  Leaf,
  Layers,
  Microscope,
  Network,
  RefreshCw,
  Shield,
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
        to: '/material-intelligence',
        label: 'Material Intelligence',
        icon: Microscope,
        description: 'Scientific material profiles, properties and comparability.',
      },
      {
        to: '/application-suitability',
        label: 'Application Suitability',
        icon: CheckCircle2,
        description: 'Evidence-based material-to-application suitability assessments.',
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
    label: 'Knowledge Graph',
    items: [
      {
        to: '/knowledge-graph',
        label: 'Graph Explorer',
        icon: Network,
        description: 'Explore organisations, facilities, processes, and resource flows.',
      },
      {
        to: '/knowledge-graph',
        label: 'Facilities',
        icon: Building2,
        description: 'Industrial facilities and their operating organisation.',
      },
      {
        to: '/knowledge-graph',
        label: 'Industrial Processes',
        icon: Cpu,
        description: 'Manufacturing, treatment, and recovery processes.',
      },
      {
        to: '/knowledge-graph',
        label: 'Materials & By-products',
        icon: Leaf,
        description: 'Raw materials, waste streams, by-products, recovered resources.',
      },
      {
        to: '/knowledge-graph',
        label: 'Resource Flows',
        icon: ArrowRight,
        description: 'Material flows between processes and applications.',
      },
      {
        to: '/knowledge-graph',
        label: 'Symbiosis Pathways',
        icon: RefreshCw,
        description: 'Proposed and verified resource recovery pathways.',
      },
      {
        to: '/knowledge-graph',
        label: 'Relationship Review',
        icon: Shield,
        description: 'Review proposed and verified graph relationships.',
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
