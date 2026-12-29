import { type LucideIcon } from 'lucide-react';
import { Link } from 'react-router-dom';
import { cn } from '@/utils/cn';

interface EditorialHeroAction {
  label: string;
  href: string;
  icon?: LucideIcon;
  variant?: 'primary' | 'secondary' | 'ghost';
}

interface EditorialHeroProps {
  eyebrow?: string;
  headline: string;
  description: string;
  actions?: EditorialHeroAction[];
  illustration?: React.ReactNode;
  meta?: string;
  /** Section accent colour: 'sage' | 'pink' | 'cyan' | 'amber' | 'dusty-blue' | 'terracotta' */
  accent?: 'sage' | 'pink' | 'cyan' | 'amber' | 'dusty-blue' | 'terracotta';
}

const ACCENT_RULE_CLASS: Record<string, string> = {
  sage: 'section-rule-sage',
  pink: 'section-rule-pink',
  cyan: 'section-rule-cyan',
  amber: 'section-rule-amber',
  'dusty-blue': 'section-rule-dusty-blue',
  terracotta: 'section-rule-terracotta',
};

const ACCENT_TINT_CLASS: Record<string, string> = {
  sage: 'bg-circuit-sage-light',
  pink: 'bg-circuit-pink-light',
  cyan: 'bg-circuit-cyan-light',
  amber: 'bg-circuit-amber-light',
  'dusty-blue': 'bg-circuit-dusty-blue-light',
  terracotta: 'bg-circuit-terracotta-light',
};

export function EditorialHero({
  eyebrow = 'INDUSTRIAL RESOURCE INTELLIGENCE',
  headline,
  description,
  actions = [],
  illustration,
  meta,
  accent = 'sage',
}: EditorialHeroProps) {
  const accentRuleClass = ACCENT_RULE_CLASS[accent] ?? 'section-rule-sage';
  const illustrationTint = ACCENT_TINT_CLASS[accent] ?? 'bg-circuit-sage-light';

  return (
    <section
      className="relative overflow-hidden rounded-xl border border-circuit-border graph-paper"
      aria-labelledby="hero-heading"
    >
      <div className={cn(
        "grid items-center",
        illustration ? "lg:grid-cols-[1.2fr_0.8fr]" : "grid-cols-1"
      )}>
        <div className="relative z-10 p-8 sm:p-10 lg:p-12">
          <div className="flex items-center justify-between gap-4 mb-6">
            <div className="space-y-2">
              <p className="eyebrow">{eyebrow}</p>
              <span className={accentRuleClass} aria-hidden="true" />
            </div>
            {meta && (
              <span className="hidden sm:inline-block font-mono text-xs uppercase tracking-widest text-circuit-muted">
                {meta}
              </span>
            )}
          </div>

          <h1
            id="hero-heading"
            className="font-display text-major sm:text-hero font-normal text-circuit-text leading-tight tracking-tighter mb-6 text-balance"
          >
            {headline}
          </h1>

          <p className="font-body text-lg leading-relaxed text-circuit-secondary mb-8 max-w-2xl">
            {description}
          </p>

          {actions.length > 0 && (
            <div className="flex flex-wrap gap-3">
              {actions.map((action) => {
                const Icon = action.icon;
                return (
                  <Link
                    key={action.label}
                    to={action.href}
                    className={cn(
                      'inline-flex items-center gap-2 rounded-pill px-6 py-3 font-body text-sm font-semibold transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2',
                      action.variant === 'primary' &&
                        'border border-circuit-sage bg-circuit-sage text-circuit-ink hover:bg-circuit-sage-dark hover:border-circuit-sage-dark focus-visible:ring-circuit-sage active:scale-[0.98]',
                      action.variant === 'secondary' &&
                        'border border-circuit-border bg-transparent text-circuit-text hover:border-circuit-sage hover:bg-circuit-surface focus-visible:ring-circuit-sage active:scale-[0.98]',
                      action.variant === 'ghost' &&
                        'border-transparent bg-transparent text-circuit-secondary hover:bg-circuit-surface hover:text-circuit-sage active:scale-[0.98]'
                    )}
                  >
                    {Icon && <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />}
                    <span>{action.label}</span>
                  </Link>
                );
              })}
            </div>
          )}
        </div>

        {illustration && (
          <div className={cn(
            'relative flex items-center justify-center border-t lg:border-t-0 lg:border-l border-circuit-border px-6 py-10 lg:h-full lg:min-h-[480px]',
            illustrationTint,
          )}>
            <div className="w-full max-w-md">{illustration}</div>
          </div>
        )}
      </div>
    </section>
  );
}
