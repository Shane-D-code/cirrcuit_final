import { ChevronLeft, ChevronRight, X } from 'lucide-react';
import { NavLink, useLocation } from 'react-router-dom';
import { NAV_SECTIONS, getSectionKey } from '@/app/navigation';
import { CircuitLogo } from '@/components/layout/AppShell';
import { useUiStore } from '@/stores/uiStore';
import { useAuthStore } from '@/stores/authStore';
import { cn } from '@/utils/cn';
import { formatRole } from '@/utils/format';

export function Sidebar() {
  const location = useLocation();
  const sidebarOpen = useUiStore((state) => state.sidebarOpen);
  const sidebarCollapsed = useUiStore((state) => state.sidebarCollapsed);
  const closeSidebar = useUiStore((state) => state.closeSidebar);
  const toggleSidebarCollapsed = useUiStore((state) => state.toggleSidebarCollapsed);
  const activeSection = getSectionKey(location.pathname);
  const user = useAuthStore((state) => state.user);

  const visibleSections = NAV_SECTIONS.filter((section) => {
    if (!section.allowedRoles || !user) return true;
    return section.allowedRoles.includes(user.role);
  });

  return (
    <aside
      id="app-sidebar"
      aria-label="Primary navigation"
      className={cn(
        'fixed inset-y-0 left-0 z-40 flex flex-col border-r border-circuit-border bg-circuit-surface text-circuit-text transition-all duration-200 ease-out lg:translate-x-0',
        sidebarCollapsed ? 'lg:w-[72px]' : 'w-64',
        sidebarOpen ? 'translate-x-0' : '-translate-x-full',
      )}
    >
      <div className="flex h-[64px] items-center justify-between border-b border-circuit-border px-4">
        <NavLink
          to="/overview"
          onClick={closeSidebar}
          className="flex items-center gap-2.5 rounded-pill focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-accent"
          aria-label="CIRCUIT overview"
        >
          <CircuitLogo className="h-6 w-6 shrink-0 text-circuit-accent" />
          {!sidebarCollapsed ? (
            <span className="font-display text-xl uppercase tracking-[0.1em] text-circuit-text leading-none">
              CIRCUIT
            </span>
          ) : null}
        </NavLink>

        <button
          type="button"
          onClick={toggleSidebarCollapsed}
          className="hidden lg:flex h-7 w-7 items-center justify-center rounded-pill border border-circuit-border/60 text-circuit-accent hover:bg-circuit-bg hover:text-circuit-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-accent"
          aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          title={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {sidebarCollapsed ? (
            <ChevronRight className="h-4 w-4" aria-hidden="true" />
          ) : (
            <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          )}
        </button>

        <button
          type="button"
          onClick={closeSidebar}
          className="flex h-8 w-8 items-center justify-center rounded-pill text-circuit-accent hover:bg-circuit-bg hover:text-circuit-primary lg:hidden"
          aria-label="Close navigation"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      {!sidebarCollapsed ? (
        <div className="px-4 pb-2 pt-5">
          <p className="font-mono text-[10px] font-medium uppercase tracking-[0.2em] text-circuit-secondary/70">
            Workspaces
          </p>
        </div>
      ) : (
        <div className="pt-4" />
      )}

      <nav aria-label="Workspaces" className="flex-1 space-y-1 overflow-y-auto px-2.5 pb-6">
        {visibleSections.map((section) => {
          const isActive = activeSection === section.key;
          const sectionColorClass = `circuit-${section.color}`;
          const sectionColorDarkClass = `circuit-${section.color}-dark`;
          return (
            <NavLink
              key={section.key}
              to={section.route}
              end={section.route === '/overview'}
              onClick={closeSidebar}
              title={sidebarCollapsed ? section.label : section.items[0]?.description}
              className={cn(
                'group relative flex w-full items-center gap-3 rounded-lg border px-3 py-2.5 text-sm transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-accent',
                isActive
                  ? `border-${sectionColorClass}/60 bg-${sectionColorClass}/10 font-medium text-${sectionColorDarkClass}`
                  : 'border-transparent text-circuit-text/70 hover:bg-circuit-bg hover:text-circuit-primary',
                sidebarCollapsed && 'justify-center px-2',
              )}
            >
              {isActive ? (
                <span
                  className={`absolute left-0 top-1 bottom-1 w-[2px] bg-${sectionColorClass}`}
                  aria-hidden="true"
                />
              ) : null}
              <section.icon
                className={cn(
                  'h-[18px] w-[18px] shrink-0 transition-colors',
                  isActive
                    ? `text-${sectionColorDarkClass}`
                    : 'text-circuit-secondary/60 group-hover:text-circuit-primary',
                )}
                aria-hidden="true"
              />
              {!sidebarCollapsed ? (
                <span className="truncate leading-none">{section.label}</span>
              ) : null}
            </NavLink>
          );
        })}
      </nav>

      {user ? (
        <div className="border-t border-circuit-border px-3 py-3">
          <div
            className={cn(
              'flex items-center gap-2.5 rounded-pill border border-circuit-border bg-circuit-surface/50 px-2.5 py-2',
              sidebarCollapsed && 'justify-center px-1.5',
            )}
          >
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-pill bg-circuit-accent font-mono text-[11px] font-semibold text-circuit-surface">
              {user.full_name.charAt(0).toUpperCase()}
            </span>
            {!sidebarCollapsed ? (
              <div className="min-w-0">
                <p className="truncate text-xs font-medium text-circuit-text leading-tight">
                  {user.full_name}
                </p>
                <p className="mt-0.5 font-mono text-[9px] uppercase tracking-[0.16em] text-circuit-secondary">
                  {formatRole(user.role)}
                </p>
              </div>
            ) : null}
          </div>
        </div>
      ) : null}
    </aside>
  );
}
