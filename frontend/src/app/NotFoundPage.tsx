import { ArrowLeft, Compass } from 'lucide-react';
import { Link } from 'react-router-dom';
import { PageContainer } from '@/components/layout/PageContainer';
import { Card } from '@/components/ui/Card';

export function NotFoundPage() {
  return (
    <PageContainer>
      <Card className="mx-auto mt-10 max-w-xl p-8 text-center sm:p-12">
        <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl border border-circuit-border-strong bg-circuit-raised text-circuit-muted">
          <Compass className="h-5 w-5" aria-hidden="true" />
        </span>
        <p className="mt-6 font-mono text-xs uppercase tracking-[0.2em] text-circuit-emerald">
          404 · Off the network
        </p>
        <h2 className="mt-3 text-2xl font-semibold tracking-tight text-circuit-text">
          This page does not exist
        </h2>
        <p className="mx-auto mt-3 max-w-md text-sm leading-relaxed text-circuit-muted">
          The address may be incorrect, or the section has not been added to this CIRCUIT
          foundation build.
        </p>
        <Link
          to="/"
          className="mt-6 inline-flex h-10 items-center gap-2 rounded-lg border border-circuit-border-strong bg-circuit-raised/70 px-4 text-sm font-medium text-circuit-text transition-colors hover:border-circuit-emerald/50 hover:bg-circuit-overlay focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-emerald/30"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Back to overview
        </Link>
      </Card>
    </PageContainer>
  );
}
