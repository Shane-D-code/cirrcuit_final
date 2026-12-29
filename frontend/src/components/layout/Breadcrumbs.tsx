import { useLocation } from 'react-router-dom';
import { Link } from 'react-router-dom';
import { ChevronRight } from 'lucide-react';

const SECTION_LABELS: Record<string, string> = {
  overview: 'Overview',
  resources: 'Materials & Resources',
  compliance: 'Compliance & Standards',
  network: 'Industrial Network',
  exchange: 'Exchange',
  transactions: 'Transactions & Logistics',
  intelligence: 'Intelligence',
  administration: 'Administration',
};

const PAGE_LABELS: Record<string, string> = {
  documents: 'Documents',
  materials: 'Materials',
  properties: 'Properties',
  evidence: 'Evidence',
  quality: 'Quality',
  forecasting: 'Forecasting',
  recovery: 'Recovery',
  predictive: 'Predictive',
  governance: 'Governance',
  new: 'New',
  history: 'History',
  library: 'Library',
  obligations: 'Obligations',
  standards: 'Standards',
  'review-queue': 'Review Queue',
  facilities: 'Facilities',
  processes: 'Processes',
  'resource-flows': 'Resource Flows',
  graph: 'Graph Explorer',
  users: 'Users and Roles',
  audit: 'Audit Trail',
  health: 'System Health',
  quotes: 'Quote Requests',
  inbox: 'Quote Inbox',
  orders: 'Orders',
  shipments: 'Shipments',
  'custody-timeline': 'Custody Timeline',
  disputes: 'Disputes',
  notifications: 'Notifications',
  opportunities: 'Opportunities',
};

export function Breadcrumbs() {
  const { pathname } = useLocation();

  const segments = pathname.split('/').filter(Boolean).filter((segment) => segment !== 'overview');

  const items: Array<{ label: string; to: string }> = [];
  let path = '';
  for (const segment of segments) {
    path = `${path}/${segment}`;
    const isEntityId =
      /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(
        segment,
      );
    const label =
      (isEntityId ? 'Details' : undefined) ??
      PAGE_LABELS[segment] ??
      SECTION_LABELS[segment] ??
      segment;
    items.push({ label, to: path });
  }

  if (items.length === 0) return null;

  return (
    <nav
      aria-label="Breadcrumb"
      className="flex flex-wrap items-center gap-1 text-[10px] font-mono uppercase tracking-[0.16em] text-circuit-secondary"
    >
      <ol className="flex flex-wrap items-center gap-1.5">
        {items.map((item, index) => {
          const isLast = index === items.length - 1;
          return (
            <li key={item.to} className="flex items-center gap-1.5">
              {!isLast ? (
                <>
                  <Link
                    to={item.to}
                    className="text-circuit-secondary hover:text-circuit-primary transition-colors"
                  >
                    {item.label}
                  </Link>
                  <ChevronRight className="h-3 w-3" aria-hidden="true" />
                </>
              ) : (
                <span className="text-circuit-text">{item.label}</span>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
