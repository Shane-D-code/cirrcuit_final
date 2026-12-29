import { NavLink, useMatches } from 'react-router-dom';
import { NAV_SECTIONS } from '@/app/navigation';
import { cn } from '@/utils/cn';

export function MobileNavigation() {
  const matches = useMatches();

  const isSectionActive = (route: string, end: boolean) =>
    matches.some((m) => (end ? m.pathname === route : m.pathname === route || m.pathname.startsWith(`${route}/`)));

  return (
    <nav
      aria-label="Workspaces"
      className="fixed bottom-0 left-0 right-0 z-40 flex justify-around border-t border-circuit-border bg-circuit-surface/95 backdrop-blur-md px-4 py-2.5 lg:hidden"
    >
      {NAV_SECTIONS.map((section) => {
        const sectionColorDark = `circuit-${section.color}-dark`;
        const isActive = isSectionActive(section.route, section.route === '/overview');
        return (
          <NavLink
            key={section.key}
            to={section.route}
            end={section.route === '/overview'}
            className={cn(
              'flex flex-col items-center gap-1 px-2 py-1.5 text-[10px] font-medium transition-colors',
              isActive
                ? `text-${sectionColorDark}`
                : 'text-circuit-secondary',
            )}
            title={section.items[0]?.description}
          >
            <section.icon
              className={cn(
                'h-4 w-4 shrink-0 transition-colors',
                isActive ? `text-${sectionColorDark}` : 'text-circuit-secondary',
              )}
              aria-hidden="true"
            />
            <span className="leading-none">{section.label}</span>
          </NavLink>
        );
      })}
    </nav>
  );
}
