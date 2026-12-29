import { NavLink } from 'react-router-dom';
import { cn } from '@/utils/cn';

interface SecondaryTab {
  to: string;
  label: string;
  end?: boolean;
}

interface SecondaryTabsProps {
  tabs: SecondaryTab[];
  className?: string;
}

export function SecondaryTabs({ tabs, className }: SecondaryTabsProps) {
  return (
    <nav
      aria-label="Section navigation"
      className={cn(
        'flex flex-wrap items-center gap-1',
        className,
      )}
    >
      {tabs.map((tab) => (
        <NavLink
          key={tab.to}
          to={tab.to}
          end={tab.end ?? false}
          className={({ isActive: linkActive }) =>
            cn(
              'shrink-0 whitespace-nowrap rounded-lg px-3 py-2 font-mono text-[10px] font-medium uppercase tracking-[0.18em] transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-primary/40',
              linkActive
                ? 'bg-circuit-accent text-circuit-surface border border-circuit-accent'
                : 'border-transparent text-circuit-secondary hover:bg-circuit-bg hover:text-circuit-primary',
            )
          }
        >
          {tab.label}
        </NavLink>
      ))}
    </nav>
  );
}
