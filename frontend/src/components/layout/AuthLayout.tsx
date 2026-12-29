import type { ReactNode } from 'react';
import { ShieldCheck } from 'lucide-react';
import { CircuitLogo } from '@/components/layout/AppShell';
import { IndustrialLandscape } from '@/assets/illustrations/industrial-landscape';

interface AuthLayoutProps {
  children: ReactNode;
}

export function AuthLayout({ children }: AuthLayoutProps) {
  return (
    <div className="min-h-screen bg-circuit-bg text-circuit-text paper-grain">
      <div className="mx-auto grid min-h-screen w-full max-w-[1440px] lg:grid-cols-[1.05fr_0.95fr]">
        <aside className="hidden flex-col justify-between border-r border-circuit-border bg-circuit-surface p-10 lg:flex xl:p-14">
          <div className="space-y-8">
            <div className="flex items-center gap-3">
              <CircuitLogo className="h-7 w-7 text-circuit-accent" />
              <span className="font-display text-3xl uppercase tracking-[0.1em] text-circuit-accent leading-none">
                CIRCUIT
              </span>
            </div>

            <div className="max-w-xl space-y-3">
              <p className="eyebrow">Industrial Resource Intelligence</p>
              <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
              <h1 className="font-display text-5xl uppercase tracking-[0.03em] text-circuit-accent leading-[0.95] pt-2">
                Turn waste into opportunity
              </h1>
              <p className="text-base leading-relaxed text-circuit-secondary max-w-lg">
                CIRCUIT turns industrial documents into evidence-backed material assessments,
                verifies compliance against governing standards, and maps circular reuse across
                facilities.
              </p>
            </div>

            <div className="border border-circuit-border bg-circuit-bg/60 p-4 rounded-lg">
              <IndustrialLandscape className="w-full h-auto max-h-[260px]" />
            </div>
          </div>

          <div className="border-t border-circuit-border pt-5 flex items-start gap-2.5 text-xs leading-relaxed text-circuit-secondary">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-circuit-accent" aria-hidden="true" />
            <p>
              Organisation-scoped tenant isolation, role-based access control, and append-only
              audit logging are enforced on every request.
            </p>
          </div>
        </aside>

        <main className="flex min-h-screen flex-col px-5 py-7 sm:px-10 lg:px-12 xl:px-16">
          <div className="flex items-center gap-2.5 lg:hidden">
            <CircuitLogo className="h-6 w-6 text-circuit-accent" />
            <span className="font-display text-2xl uppercase tracking-[0.1em] text-circuit-accent leading-none">
              CIRCUIT
            </span>
          </div>

          <div className="flex flex-1 items-center justify-center py-8">
            <div className="w-full max-w-md animate-fade-up">{children}</div>
          </div>

          <p className="text-center font-mono text-[10px] uppercase tracking-[0.2em] text-circuit-secondary">
            CIRCUIT · Evidence-Backed Material Intelligence
          </p>
        </main>
      </div>
    </div>
  );
}
