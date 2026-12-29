import { NavLink } from 'react-router-dom';
import { type LucideIcon } from 'lucide-react';
import { cn } from '@/utils/cn';

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  description: string;
}

interface WorkspaceNavProps {
  items: NavItem[];
  currentPath: string;
}

/**
 * Sub-navigation for workspace sections.
 * Displays as horizontal pills on desktop, stacked on mobile.
 */
export function WorkspaceNav({ items }: WorkspaceNavProps) {
  return (
    <nav
      aria-label="Workspace navigation"
      className="border-b border-circuit-border bg-circuit-surface/50 -mx-4 sm:-mx-6 lg:-mx-8 px-4 sm:px-6 lg:px-8 py-3"
    >
      <div className="flex items-center gap-2 overflow-x-auto">
        {items.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to.split('/').length <= 2}
            title={item.description}
            className={({ isActive }) =>
              cn(
                'inline-flex items-center gap-2 whitespace-nowrap rounded-lg px-3 py-2 text-sm font-medium transition-colors',
                isActive
                  ? 'bg-circuit-accent text-circuit-surface'
                  : 'text-circuit-secondary hover:bg-circuit-bg hover:text-circuit-text',
              )
            }
          >
            <item.icon className="h-4 w-4 shrink-0" aria-hidden="true" />
            {item.label}
          </NavLink>
        ))}
      </div>
    </nav>
  );
}
