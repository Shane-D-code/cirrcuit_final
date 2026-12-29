import { ChevronDown } from 'lucide-react';
import { Link, NavLink } from 'react-router-dom';
import { NAV_SECTIONS } from '@/app/navigation';
import { useAuthStore } from '@/stores/authStore';
import { useLogout } from '@/hooks/useLogout';
import { formatRole } from '@/utils/format';
import { cn } from '@/utils/cn';
import { useEffect, useRef, useState } from 'react';

interface TopNavigationProps {
  mobile?: boolean;
}

export function TopNavigation({ mobile = false }: TopNavigationProps) {
  const user = useAuthStore((state) => state.user);

  const visibleSections = NAV_SECTIONS.filter((section) => {
    if (!section.allowedRoles || !user) return true;
    return section.allowedRoles.includes(user.role);
  });

  if (mobile) {
    return (
      <nav aria-label="Primary navigation" className="space-y-1">
        {visibleSections.map((section) => (
          <NavLink
            key={section.key}
            to={section.route}
            end={section.route === '/overview'}
            className={({ isActive }) => {
              const sectionColor = `circuit-${section.color}`;
              const sectionColorDark = `circuit-${section.color}-dark`;
              return cn(
                'flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                isActive
                  ? `bg-${sectionColor}/10 text-${sectionColorDark} border border-${sectionColor}/30`
                  : 'text-circuit-text hover:bg-circuit-bg',
              )
            }}
          >
            <section.icon className="h-4 w-4 shrink-0" aria-hidden="true" />
            {section.label}
          </NavLink>
        ))}
        <div className="pt-3 mt-3 border-t border-circuit-border">
          <UserControls mobile />
        </div>
      </nav>
    );
  }

  return (
    <nav aria-label="Primary navigation" className="flex items-center gap-1">
      {visibleSections.map((section) => (
        <NavLink
          key={section.key}
          to={section.route}
          end={section.route === '/overview'}
          className={({ isActive }) => {
            const sectionColor = `circuit-${section.color}`;
            const sectionColorDark = `circuit-${section.color}-dark`;
            return cn(
              'shrink-0 whitespace-nowrap rounded-lg px-3 py-2 text-sm font-medium transition-colors',
              isActive
                ? `bg-${sectionColor} text-${sectionColorDark}`
                : 'text-circuit-secondary hover:bg-circuit-bg hover:text-circuit-text',
            )
          }}
          title={section.items[0]?.description}
        >
          {section.label}
        </NavLink>
      ))}
    </nav>
  );
}

interface UserControlsProps {
  mobile?: boolean;
}

export function UserControls({ mobile = false }: UserControlsProps) {
  const user = useAuthStore((state) => state.user);
  const logout = useLogout();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!menuOpen) return;
    const handlePointerDown = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMenuOpen(false);
    };
    document.addEventListener('mousedown', handlePointerDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handlePointerDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [menuOpen]);

  if (!user) return null;

  if (mobile) {
    return (
      <div className="space-y-2">
        <div className="flex items-center gap-3 rounded-lg border border-circuit-border bg-circuit-bg px-3 py-2.5">
          <span className="flex h-8 w-8 items-center justify-center rounded-full bg-circuit-accent font-mono text-xs font-semibold text-circuit-surface">
            {user.full_name.charAt(0).toUpperCase()}
          </span>
          <div className="flex-1 min-w-0">
            <p className="truncate text-sm font-medium text-circuit-text">{user.full_name}</p>
            <p className="mt-0.5 font-mono text-[9px] uppercase tracking-wider text-circuit-secondary">
              {formatRole(user.role)}
            </p>
          </div>
        </div>
        <Link
          to="/account"
          className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-circuit-text transition-colors hover:bg-circuit-bg"
        >
          Account settings
        </Link>
        <button
          type="button"
          onClick={() => logout.mutate()}
          disabled={logout.isPending}
          className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-circuit-error transition-colors hover:bg-circuit-error/10 disabled:cursor-wait disabled:opacity-60"
        >
          {logout.isPending ? 'Signing out…' : 'Sign out'}
        </button>
      </div>
    );
  }

  return (
    <div className="relative" ref={menuRef}>
      <button
        type="button"
        onClick={() => setMenuOpen((open) => !open)}
        aria-haspopup="menu"
        aria-expanded={menuOpen}
        aria-label={`Open account menu for ${user.full_name}`}
        className="flex items-center gap-2 rounded-lg border border-circuit-border bg-circuit-surface px-3 py-1.5 text-sm font-medium text-circuit-text transition-colors hover:border-circuit-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-accent focus-visible:ring-offset-2"
      >
        <span className="flex h-7 w-7 items-center justify-center rounded-full bg-circuit-accent font-mono text-[10px] font-semibold text-circuit-surface">
          {user.full_name.charAt(0).toUpperCase()}
        </span>
        <span className="hidden xl:block">
          <span className="block truncate max-w-[120px] text-sm font-medium text-circuit-text">
            {user.full_name.split(' ')[0]}
          </span>
        </span>
        <ChevronDown
          className={cn(
            'h-3.5 w-3.5 text-circuit-secondary transition-transform duration-150',
            menuOpen && 'rotate-180'
          )}
          aria-hidden="true"
        />
      </button>

      {menuOpen && (
        <div
          role="menu"
          aria-label="Account menu"
          className="absolute right-0 mt-2 w-64 animate-fade-in rounded-lg border border-circuit-border bg-circuit-surface p-1.5 shadow-panel"
        >
          <div className="border-b border-circuit-border px-3 py-2.5">
            <p className="truncate text-sm font-medium text-circuit-text">{user.full_name}</p>
            <p className="mt-0.5 truncate text-xs text-circuit-secondary">{user.email}</p>
            <p className="mt-1.5 font-mono text-[10px] uppercase tracking-wider text-circuit-accent">
              {formatRole(user.role)}
            </p>
          </div>
          <Link
            to="/account"
            role="menuitem"
            onClick={() => setMenuOpen(false)}
            className="mt-1 flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-circuit-text transition-colors hover:bg-circuit-bg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-accent"
          >
            Account settings
          </Link>
          <button
            type="button"
            role="menuitem"
            onClick={() => logout.mutate()}
            disabled={logout.isPending}
            className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-circuit-error transition-colors hover:bg-circuit-error/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-error/20 disabled:cursor-wait disabled:opacity-60"
          >
            {logout.isPending ? 'Signing out…' : 'Sign out'}
          </button>
        </div>
      )}
    </div>
  );
}
