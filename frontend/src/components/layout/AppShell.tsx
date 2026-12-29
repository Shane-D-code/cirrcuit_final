import { Outlet } from 'react-router-dom';
import { Header } from '@/components/layout/Header';
import { Sidebar } from '@/components/layout/Sidebar';

/**
 * CIRCUIT geometric editorial-industrial mark.
 */
export function CircuitLogo(props: React.SVGProps<SVGSVGElement>) {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 32 32"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="square"
      strokeLinejoin="miter"
      aria-hidden="true"
      {...props}
    >
      <path d="M 5 25 A 11 11 0 0 1 27 25" />
      <line x1="16" y1="5" x2="16" y2="25" />
      <line x1="9" y1="25" x2="23" y2="25" />
      <rect x="14" y="13" width="4" height="4" fill="currentColor" />
    </svg>
  );
}

export function AppShell() {
  return (
    <div className="min-h-screen bg-circuit-bg text-circuit-text">
      <div className="flex min-h-screen flex-col">
        <Header />
        <div className="flex-1 min-w-0 relative">
          <Sidebar />
          <main className="flex-1 min-w-0">
            <div className="mx-auto w-full max-w-[1440px] px-4 py-8 sm:px-6 lg:px-8 lg:pl-20">
              <Outlet />
            </div>
          </main>
        </div>
        <footer className="shrink-0 bg-circuit-deep text-circuit-surface px-4 py-8 sm:px-6 lg:px-8 border-t border-circuit-border">
          <div className="mx-auto max-w-[1440px]">
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6 mb-6">
              <div className="flex items-center gap-3">
                <CircuitLogo className="h-6 w-6 text-circuit-accent" />
                <span className="font-heading text-xl font-bold uppercase tracking-wider text-circuit-surface leading-none">
                  CIRCUIT
                </span>
              </div>
              <div className="flex flex-wrap gap-6 text-sm">
                <a href="/overview" className="text-circuit-surface/70 hover:text-circuit-surface transition-colors">
                  Overview
                </a>
                <a href="/materials" className="text-circuit-surface/70 hover:text-circuit-surface transition-colors">
                  Materials
                </a>
                <a href="/compliance" className="text-circuit-surface/70 hover:text-circuit-surface transition-colors">
                  Compliance
                </a>
                <a href="/network" className="text-circuit-surface/70 hover:text-circuit-surface transition-colors">
                  Network
                </a>
                <a href="/exchange" className="text-circuit-surface/70 hover:text-circuit-surface transition-colors">
                  Exchange
                </a>
              </div>
            </div>
            <div className="border-t border-circuit-surface/20 pt-6">
              <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
                <p className="font-body text-sm text-circuit-surface/60">
                  Evidence-backed material intelligence for circular industrial reuse.
                </p>
                <span className="font-mono text-xs uppercase tracking-widest text-circuit-surface/50">
                  v0.1.0
                </span>
              </div>
            </div>
          </div>
        </footer>
      </div>
    </div>
  );
}
