import { useAuthStore } from '@/stores/authStore';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { LayoutDashboard, Shield, UserRound } from 'lucide-react';
import { formatRole } from '@/utils/format';

const ROLE_DESCRIPTIONS: Record<string, string> = {
  ADMIN: 'Full organisation access: can manage settings, users, documents, assessments and standards.',
  ANALYST: 'Can ingest documents, run assessments, review observations and standards.',
  OPERATOR: 'Can ingest documents and run assessments; read-only on governance.',
  VIEWER: 'Read-only access to all organisation data.',
};

export function UsersRolesPage() {
  const user = useAuthStore((state) => state.user);

  if (!user) return null;

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <UserRound className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
        <h2 className="text-lg font-serif font-medium text-circuit-text">
          Users and roles
        </h2>
      </div>
      <p className="text-sm text-circuit-secondary max-w-2xl">
        Your role determines what you can do in CIRCUIT. Access is enforced on
        every request and scoped to your organisation.
      </p>

      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
              Your account
            </h3>
          </div>
        </div>
        <div className="p-5 space-y-4">
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-lg border border-circuit-border bg-circuit-surface">
              <UserRound className="h-5 w-5 text-circuit-secondary" aria-hidden="true" />
            </div>
            <div className="min-w-0">
              <p className="text-sm font-medium text-circuit-text">{user.full_name}</p>
              <p className="mt-0.5 text-sm text-circuit-secondary truncate">
                {user.email}
              </p>
            </div>
            <Badge variant="neutral" className="text-[10px]">
              {formatRole(user.role)}
            </Badge>
          </div>

          <div className="pt-4 border-t border-circuit-border/70">
            <p className="text-sm text-circuit-secondary">{ROLE_DESCRIPTIONS[user.role]}</p>
          </div>

          <div className="grid gap-3">
            <div className="rounded-lg border border-circuit-border bg-circuit-surface p-4">
              <div className="flex items-center gap-2 mb-3">
                <Shield className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
                <span className="text-xs font-medium text-circuit-text">Role-based access control</span>
              </div>
              <ul className="space-y-2 text-xs text-circuit-secondary">
                <li className="flex items-start gap-2">
                  <span className="mt-0.5 text-[8px] text-circuit-primary">✓</span>
                  Actions are gated by your role ({user.role}).
                </li>
                <li className="flex items-start gap-2">
                  <span className="mt-0.5 text-[8px] text-circuit-primary">✓</span>
                  All data is scoped to your organisation (tenant isolation).
                </li>
                <li className="flex items-start gap-2">
                  <span className="mt-0.5 text-[8px] text-circuit-primary">✓</span>
                  Organisation administrators manage membership.
                </li>
              </ul>
            </div>
          </div>
        </div>
      </Card>

      <Card className="p-6 text-center">
        <EmptyState
          compact
          icon={LayoutDashboard}
          title="User management"
          description="Adding and managing organisation members is performed by organisation administrators through the platform administration console."
        />
      </Card>
    </div>
  );
}
