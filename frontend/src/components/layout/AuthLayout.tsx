import { Activity, FlaskConical, Recycle, ShieldCheck } from 'lucide-react';
import type { ReactNode } from 'react';
import { Badge } from '@/components/ui/Badge';

interface AuthLayoutProps {
  children: ReactNode;
}

const STEPS = [
  {
    icon: Recycle,
    title: 'Capture underutilised resources',
    description: 'Industrial waste, by-products and excess capacity become structured records.',
  },
  {
    icon: FlaskConical,
    title: 'Evaluate scientific compatibility',
    description: 'Material properties and treatment pathways are assessed with traceable evidence.',
  },
  {
    icon: Activity,
    title: 'Orchestrate verified exchanges',
    description: 'Optimise networks, simulate exchanges and issue material passports.',
  },
];

export function AuthLayout({ children }: AuthLayoutProps) {
  return (
    <div className="relative min-h-screen overflow-hidden bg-circuit-bg text-circuit-text">
      <div className="pointer-events-none absolute inset-0 surface-grid opacity-60 [background-size:44px_44px]" />
      <div className="pointer-events-none absolute -left-48 top-1/4 h-[540px] w-[540px] rounded-full bg-circuit-emerald/[0.09] blur-[130px]" />
      <div className="pointer-events-none absolute right-0 top-0 h-[420px] w-[420px] rounded-full bg-circuit-cyan/[0.045] blur-[120px]" />

      <div className="relative mx-auto grid min-h-screen w-full max-w-[1500px] lg:grid-cols-[1.04fr_0.96fr]">
        <aside className="relative hidden flex-col justify-between overflow-hidden border-r border-circuit-border/70 bg-gradient-to-br from-[#0a2017] via-[#07150f] to-[#050c09] p-10 lg:flex xl:p-14">
          <div className="pointer-events-none absolute inset-0 surface-grid opacity-40 [background-size:38px_38px]" />
          <div className="relative">
            <div className="flex items-center gap-3">
              <img src="/logo.svg" alt="CIRCUIT" className="h-12 w-auto" />
            </div>
            <div className="mt-20 max-w-xl">
              <Badge variant="lime">Industrial Symbiosis Intelligence</Badge>
              <h2 className="mt-5 text-4xl font-semibold leading-[1.12] tracking-tight text-circuit-text xl:text-[2.75rem]">
                Turn industrial by-products into verified inputs.
              </h2>
              <p className="mt-5 max-w-lg text-[15px] leading-relaxed text-circuit-muted">
                CIRCUIT connects material science, industrial knowledge and network optimisation so
                that one facility&apos;s waste becomes another facility&apos;s resource.
              </p>
            </div>

            <div className="mt-12 space-y-5">
              {STEPS.map((step, index) => {
                const Icon = step.icon;
                return (
                  <div key={step.title} className="flex items-start gap-4">
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-circuit-emerald/25 bg-circuit-emerald/[0.08] font-mono text-[11px] text-circuit-lime">
                      {String(index + 1).padStart(2, '0')}
                    </span>
                    <div>
                      <div className="flex items-center gap-2">
                        <Icon className="h-4 w-4 text-circuit-emerald" aria-hidden="true" />
                        <h3 className="text-sm font-medium text-circuit-text">{step.title}</h3>
                      </div>
                      <p className="mt-1 max-w-md text-sm leading-relaxed text-circuit-muted">
                        {step.description}
                      </p>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="relative mt-12 border-t border-circuit-border/70 pt-6">
            <div className="flex items-start gap-2.5 text-xs leading-relaxed text-circuit-faint">
              <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-circuit-emerald" aria-hidden="true" />
              <p>
                Batch 01 foundation: identity, organisation isolation, audit trails and the
                application shell. Scientific matching, simulation and optimisation modules arrive
                in later batches.
              </p>
            </div>
          </div>
        </aside>

        <main className="relative flex min-h-screen flex-col px-5 py-7 sm:px-10 lg:px-12 xl:px-20">
          <div className="lg:hidden">
            <img src="/logo.svg" alt="CIRCUIT" className="h-11 w-auto" />
          </div>
          <div className="flex flex-1 items-center justify-center py-10">
            <div className="w-full max-w-md animate-fade-up">{children}</div>
          </div>
          <p className="text-center font-mono text-[10px] uppercase tracking-[0.16em] text-circuit-faint">
            © {new Date().getFullYear()} CIRCUIT · Batch 01 Foundation
          </p>
        </main>
      </div>
    </div>
  );
}
