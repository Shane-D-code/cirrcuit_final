import { ShieldCheck, X } from 'lucide-react';
import { NavLink } from 'react-router-dom';
import { NAV_SECTIONS } from '@/app/navigation';
import { useUiStore } from '@/stores/uiStore';
import { cn } from '@/utils/cn';

export function Sidebar() {
  const sidebarOpen = useUiStore((state) => state.sidebarOpen);
  const closeSidebar = useUiStore((state) => state.closeSidebar);

  return (
    <aside
      id="app-sidebar"
      aria-label="Sidebar navigation"
      className={cn(
        'fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-circuit-border bg-gradient-to-b from-[#0a1d15] via-[#07130e] to-[#050c09] shadow-2xl transition-transform duration-200 ease-out lg:translate-x-0',
        sidebarOpen ? 'translate-x-0' : '-translate-x-full',
      )}
    >
      <div className="flex h-16 items-center justify-between border-b border-circuit-border/80 px-4">
        <NavLink
          to="/"
          onClick={closeSidebar}
          className="flex items-center rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-emerald/40"
          aria-label="CIRCUIT overview"
        >
          <img src="/logo.svg" alt="CIRCUIT" className="h-10 w-auto" />
        </NavLink>
        <button
          type="button"
          onClick={closeSidebar}
          className="flex h-8 w-8 items-center justify-center rounded-lg text-circuit-muted transition-colors hover:bg-white/[0.05] hover:text-circuit-text lg:hidden"
          aria-label="Close navigation"
        >
          <X className="h-4 w-4" aria-hidden="true" />
        </button>
      </div>

      <div className="px-4 pb-2 pt-5">
        <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-circuit-faint">
          Symbiosis OS
        </p>
      </div>

      <nav aria-label="Primary navigation" className="flex-1 space-y-6 overflow-y-auto px-3 pb-6">
        {NAV_SECTIONS.map((section) => (
          <div key={section.label}>
            <p className="px-3 pb-2 font-mono text-[10px] font-medium uppercase tracking-[0.18em] text-circuit-faint/80">
              {section.label}
            </p>
            <ul className="space-y-1">
              {section.items.map((item) => {
                const Icon = item.icon;
                return (
                  <li key={`${section.label}::${item.label}`}>
                    <NavLink
                      to={item.to}
                      end={item.to === '/'}
                      onClick={closeSidebar}
                      title={item.description}
                      className={({ isActive }) =>
                        cn(
                          'group relative flex items-center gap-3 rounded-lg border px-3 py-2.5 text-sm transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-emerald/40',
                          isActive
                            ? 'border-circuit-emerald/25 bg-circuit-emerald/[0.09] font-medium text-circuit-text shadow-[inset_2px_0_0_0_#a3e635]'
                            : 'border-transparent text-circuit-muted hover:bg-white/[0.035] hover:text-circuit-text',
                        )
                      }
                    >
                      {({ isActive }) => (
                        <>
                          <Icon
                            className={cn(
                              'h-[18px] w-[18px] shrink-0 transition-colors',
                              isActive
                                ? 'text-circuit-lime'
                                : 'text-circuit-faint group-hover:text-circuit-emerald',
                            )}
                            aria-hidden="true"
                          />
                          <span className="truncate">{item.label}</span>
                          {isActive ? (
                            <span className="ml-auto h-1.5 w-1.5 rounded-full bg-circuit-lime" aria-hidden="true" />
                          ) : null}
                        </>
                      )}
                    </NavLink>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>

      <div className="border-t border-circuit-border/80 px-4 py-4">
        <div className="flex items-start gap-2.5 rounded-lg border border-circuit-border/70 bg-circuit-void/30 px-3 py-2.5">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-circuit-emerald" aria-hidden="true" />
          <div>
            <p className="text-xs font-medium text-circuit-text">Foundation build</p>
            <p className="mt-0.5 font-mono text-[10px] uppercase tracking-[0.12em] text-circuit-faint">
              Batch 01 · v0.1.0
            </p>
          </div>
        </div>
      </div>
    </aside>
  );
}
