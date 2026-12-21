import { Bell, ChevronDown, LogOut, Menu, Search, Settings } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { getNavItem } from '@/app/navigation';
import { useLogout } from '@/hooks/useLogout';
import { useAuthStore } from '@/stores/authStore';
import { useUiStore } from '@/stores/uiStore';
import { formatRole, getInitials } from '@/utils/format';

export function Header() {
  const location = useLocation();
  const user = useAuthStore((state) => state.user);
  const toggleSidebar = useUiStore((state) => state.toggleSidebar);
  const logout = useLogout();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  const navItem = getNavItem(location.pathname);
  const title = navItem?.label ?? 'Page not found';

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!menuOpen) {
      return;
    }
    const handlePointerDown = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handlePointerDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handlePointerDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [menuOpen]);

  if (!user) {
    return null;
  }

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-4 border-b border-circuit-border/80 bg-circuit-bg/85 px-4 backdrop-blur-md sm:px-6 lg:px-8">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={toggleSidebar}
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-circuit-border bg-circuit-surface text-circuit-muted transition-colors hover:text-circuit-text lg:hidden"
          aria-label="Open navigation"
          aria-controls="app-sidebar"
        >
          <Menu className="h-4 w-4" aria-hidden="true" />
        </button>
        <div className="min-w-0">
          <p className="hidden font-mono text-[10px] uppercase tracking-[0.16em] text-circuit-faint sm:block">
            CIRCUIT / <span className="text-circuit-muted">{title}</span>
          </p>
          <h1 className="truncate text-base font-semibold tracking-tight text-circuit-text sm:text-lg">
            {title}
          </h1>
        </div>
      </div>

      <div className="flex items-center gap-2 sm:gap-3">
        <div
          role="search"
          aria-label="Global search placeholder"
          className="hidden items-center gap-2 rounded-lg border border-circuit-border bg-circuit-void/40 px-3 py-2 xl:flex"
          title="Global search is planned for a future batch"
        >
          <Search className="h-4 w-4 text-circuit-faint" aria-hidden="true" />
          <input
            type="search"
            disabled
            aria-label="Global search — coming soon"
            placeholder="Search resources, facilities…"
            className="w-52 cursor-not-allowed bg-transparent text-xs text-circuit-muted placeholder:text-circuit-faint focus:outline-none"
          />
          <span className="rounded border border-circuit-border px-1.5 py-0.5 font-mono text-[9px] uppercase tracking-[0.14em] text-circuit-faint">
            Soon
          </span>
        </div>

        <button
          type="button"
          disabled
          aria-label="Notifications — coming soon"
          title="Notifications are planned for a future batch"
          className="flex h-9 w-9 cursor-not-allowed items-center justify-center rounded-lg border border-circuit-border bg-circuit-surface text-circuit-faint opacity-70"
        >
          <Bell className="h-4 w-4" aria-hidden="true" />
        </button>

        <div className="relative" ref={menuRef}>
          <button
            type="button"
            onClick={() => setMenuOpen((open) => !open)}
            aria-haspopup="menu"
            aria-expanded={menuOpen}
            aria-label={`Open account menu for ${user.full_name}`}
            className="flex items-center gap-2 rounded-lg border border-circuit-border bg-circuit-surface px-2 py-1.5 text-left transition-colors hover:border-circuit-border-strong hover:bg-circuit-raised focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-emerald/40"
          >
            <span className="flex h-7 w-7 items-center justify-center rounded-md bg-gradient-to-br from-circuit-emerald/25 to-circuit-cyan/15 font-mono text-[11px] font-semibold text-circuit-lime">
              {getInitials(user.full_name)}
            </span>
            <span className="hidden leading-tight md:block">
              <span className="block max-w-[140px] truncate text-xs font-medium text-circuit-text">
                {user.full_name}
              </span>
              <span className="block font-mono text-[9px] uppercase tracking-[0.12em] text-circuit-faint">
                {formatRole(user.role)}
              </span>
            </span>
            <ChevronDown
              className={`h-3.5 w-3.5 text-circuit-faint transition-transform ${menuOpen ? 'rotate-180' : ''}`}
              aria-hidden="true"
            />
          </button>

          {menuOpen ? (
            <div
              role="menu"
              aria-label="Account menu"
              className="absolute right-0 mt-2 w-64 animate-fade-in rounded-xl border border-circuit-border-strong bg-circuit-surface p-1.5 shadow-2xl"
            >
              <div className="border-b border-circuit-border px-3 py-2.5">
                <p className="truncate text-sm font-medium text-circuit-text">{user.full_name}</p>
                <p className="mt-0.5 truncate text-xs text-circuit-muted">{user.email}</p>
                <p className="mt-1.5 font-mono text-[10px] uppercase tracking-[0.12em] text-circuit-faint">
                  {formatRole(user.role)}
                </p>
              </div>
              <Link
                to="/settings"
                role="menuitem"
                onClick={() => setMenuOpen(false)}
                className="mt-1 flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-circuit-muted transition-colors hover:bg-white/[0.04] hover:text-circuit-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-emerald/40"
              >
                <Settings className="h-4 w-4" aria-hidden="true" />
                Settings
              </Link>
              <button
                type="button"
                role="menuitem"
                onClick={() => logout.mutate()}
                disabled={logout.isPending}
                className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-circuit-muted transition-colors hover:bg-circuit-danger/10 hover:text-red-300 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-danger/30 disabled:cursor-wait disabled:opacity-60"
              >
                <LogOut className="h-4 w-4" aria-hidden="true" />
                {logout.isPending ? 'Signing out…' : 'Sign out'}
              </button>
            </div>
          ) : null}
        </div>
      </div>
    </header>
  );
}
