import { Bell, Menu, Search, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LEGACY_ROUTE_REDIRECTS } from '@/app/navigation';
import { useAuthStore } from '@/stores/authStore';
import { CircuitLogo } from '@/components/layout/AppShell';
import { TopNavigation, UserControls } from '@/components/layout/TopNavigation';

export function Header() {
  const location = useLocation();
  const navigate = useNavigate();
  const user = useAuthStore((state) => state.user);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [query, setQuery] = useState('');

  const legacyTarget = LEGACY_ROUTE_REDIRECTS[location.pathname];
  useEffect(() => {
    if (legacyTarget) {
      navigate(legacyTarget, { replace: true });
    }
  }, [legacyTarget, navigate, location.pathname]);

  useEffect(() => {
    setMobileMenuOpen(false);
  }, [location.pathname]);

  if (!user) return null;

  const handleSearch = (event: React.FormEvent) => {
    event.preventDefault();
    if (!query.trim()) return;
    navigate(`/materials/explorer?search=${encodeURIComponent(query.trim())}`);
  };

  return (
    <>
      {/* Mobile menu overlay */}
      {mobileMenuOpen && (
        <>
          <button
            type="button"
            aria-label="Close navigation overlay"
            onClick={() => setMobileMenuOpen(false)}
            className="fixed inset-0 z-40 cursor-default bg-black/20 lg:hidden"
          />
          <div className="fixed inset-x-0 top-0 z-50 mx-auto max-w-md p-4 lg:hidden">
            <div className="rounded-xl border border-circuit-border bg-circuit-surface p-4 shadow-lg animate-fade-in">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2.5">
                  <CircuitLogo className="h-5 w-5 text-circuit-accent" />
                  <span className="font-heading text-lg font-bold uppercase tracking-wider text-circuit-text leading-none">
                    CIRCUIT
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => setMobileMenuOpen(false)}
                  className="flex h-9 w-9 items-center justify-center rounded-lg text-circuit-secondary hover:bg-circuit-bg hover:text-circuit-primary transition-colors"
                  aria-label="Close menu"
                >
                  <X className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
              <nav className="space-y-1">
                <TopNavigation mobile />
              </nav>
            </div>
          </div>
        </>
      )}

      <header
        className="sticky top-0 z-30 shrink-0 border-b border-circuit-border bg-circuit-bg/95 backdrop-blur-sm"
        aria-label="Global header"
      >
        <div className="mx-auto max-w-[1440px] px-4 sm:px-6 lg:px-8">
          <div className="flex h-16 items-center justify-between gap-6">
            {/* Left: Logo + Primary Navigation */}
            <div className="flex items-center gap-8">
              <Link
                to="/overview"
                className="flex items-center gap-2.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-accent focus-visible:ring-offset-2 rounded-md"
                aria-label="CIRCUIT home"
              >
                <CircuitLogo className="h-6 w-6 text-circuit-accent" />
                <span className="hidden sm:inline font-heading text-lg font-bold uppercase tracking-wider text-circuit-text leading-none">
                  CIRCUIT
                </span>
              </Link>

              {/* Desktop Navigation */}
              <div className="hidden lg:block">
                <TopNavigation />
              </div>
            </div>

            {/* Right: Search + Notifications + User */}
            <div className="flex items-center gap-3">
              {/* Search (Desktop only) */}
              <form
                onSubmit={handleSearch}
                className="hidden lg:flex w-full max-w-xs items-center gap-2 rounded-lg border border-circuit-border bg-circuit-surface px-3 py-2 transition-colors focus-within:border-circuit-primary"
              >
                <Search className="h-4 w-4 text-circuit-muted shrink-0" aria-hidden="true" />
                <input
                  type="search"
                  value={query}
                  onChange={(e) => setQuery(e.currentTarget.value)}
                  placeholder="Search materials..."
                  aria-label="Search materials"
                  className="flex-1 bg-transparent font-body text-sm text-circuit-text placeholder:text-circuit-muted focus:outline-none"
                />
              </form>

              {/* Notifications */}
              <Link
                to="/transactions/notifications"
                className="hidden sm:flex h-10 w-10 items-center justify-center rounded-lg border border-circuit-border bg-circuit-surface text-circuit-secondary transition-all hover:border-circuit-primary hover:text-circuit-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-accent focus-visible:ring-offset-2"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" aria-hidden="true" />
              </Link>

              {/* User Menu (Desktop) */}
              <div className="hidden lg:block">
                <UserControls />
              </div>

              {/* Mobile Menu Button */}
              <button
                type="button"
                onClick={() => setMobileMenuOpen(true)}
                className="flex h-10 w-10 items-center justify-center rounded-lg border border-circuit-border bg-circuit-surface text-circuit-text transition-all hover:border-circuit-primary hover:text-circuit-primary lg:hidden"
                aria-label="Open navigation menu"
                aria-expanded={mobileMenuOpen}
              >
                <Menu className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          </div>
        </div>
      </header>
    </>
  );
}
