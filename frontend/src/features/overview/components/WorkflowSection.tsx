import { Info } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { cn } from '@/utils/cn';

const WORKFLOW_STEPS = [
  {
    title: 'Capture',
    description:
      'Record industrial waste, by-products and excess capacity with facility and source context.',
  },
  {
    title: 'Characterise',
    description:
      'Extract chemical and physical material properties, each traceable to its evidence.',
  },
  {
    title: 'Discover',
    description: 'Identify potential industrial applications and prospective consumer facilities.',
  },
  {
    title: 'Match with ECHO-Match',
    description: 'Evaluate scientific compatibility and the treatment each application requires.',
  },
  {
    title: 'Transform with PATHFINDER',
    description: 'Design treatment pathways that meet the quality constraints of the receiving process.',
  },
  {
    title: 'Optimise with SYNERGY-OPT',
    description: 'Balance transport, allocation and environmental outcomes across the network.',
  },
  {
    title: 'Simulate and trace',
    description: 'Validate the exchange in a digital twin and issue a traceable material passport.',
  },
];

export function WorkflowSection() {
  return (
    <Card className="p-5 sm:p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="eyebrow">Industrial symbiosis workflow</p>
          <h2 className="mt-2 text-lg font-semibold tracking-tight text-circuit-text">
            From by-product to verified input
          </h2>
        </div>
        <span className={`rounded-full border px-3 py-1 font-mono text-[10px] uppercase tracking-[0.12em] border-circuit-sage bg-circuit-sage/10 text-circuit-sage-dark`}>
          Planned · Fly ash → cement
        </span>
      </div>

      <p className="mt-3 max-w-3xl text-sm leading-relaxed text-circuit-muted">
        CIRCUIT is designed to connect material science, industrial demand and logistics. The first
        end-to-end demonstration will follow fly ash from a thermal power plant into cement
        manufacturing. The workflow below describes the target platform; these scientific modules
        are not active in Batch 01.
      </p>

      <ol className="mt-6 grid gap-x-8 gap-y-5 sm:grid-cols-2">
        {WORKFLOW_STEPS.map((step, index) => (
          <li key={step.title} className="flex gap-3">
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md border border-circuit-sage/20 bg-circuit-sage/5 font-mono text-[10px] font-medium text-circuit-sage-dark">
              {String(index + 1).padStart(2, '0')}
            </span>
            <div>
              <h3 className="text-sm font-medium text-circuit-text">{step.title}</h3>
              <p className="mt-1 text-xs leading-relaxed text-circuit-muted">{step.description}</p>
            </div>
          </li>
        ))}
      </ol>

      <div className={cn(
        'mt-6 flex items-start gap-2.5 rounded-lg border border-circuit-cyan/20 bg-circuit-cyan/5 px-3.5 py-3',
      )}>
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-circuit-cyan-dark" aria-hidden="true" />
        <p className="text-xs leading-relaxed text-circuit-muted">
          No scientific analysis, matching or simulation has occurred yet. Metrics on this page
          intentionally show empty states until those modules are implemented.
        </p>
      </div>
    </Card>
  );
}
