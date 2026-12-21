import { useEffect } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { Header } from '@/components/layout/Header';
import { Sidebar } from '@/components/layout/Sidebar';
import { useUiStore } from '@/stores/uiStore';

export function AppShell() {
  const location = useLocation();
  const sidebarOpen = useUiStore((state) => state.sidebarOpen);
  const closeSidebar = useUiStore((state) => state.closeSidebar);

  useEffect(() => {
    closeSidebar();
  }, [location.pathname, closeSidebar]);

  return (
    <div className="min-h-screen bg-circuit-bg text-circuit-text">
      <Sidebar />
      {sidebarOpen ? (
        <button
          type="button"
          aria-label="Close navigation overlay"
          onClick={closeSidebar}
          className="fixed inset-0 z-30 cursor-default bg-black/70 backdrop-blur-sm lg:hidden"
        />
      ) : null}

      <div className="flex min-h-screen flex-col lg:pl-64">
        <Header />
        <main className="flex-1">
          <Outlet />
        </main>
        <footer className="border-t border-circuit-border/60 px-4 py-4 sm:px-6 lg:px-8">
          <div className="mx-auto flex max-w-[1480px] flex-wrap items-center justify-between gap-2 text-[11px] text-circuit-faint">
            <span>CIRCUIT · Global Industrial Symbiosis Intelligence &amp; Orchestration</span>
            <span className="font-mono uppercase tracking-[0.14em]">Batch 01 Foundation · v0.1.0</span>
          </div>
        </footer>
      </div>
    </div>
  );
}
