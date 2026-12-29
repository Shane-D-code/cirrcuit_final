import { useState } from 'react';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { Button } from '@/components/ui/Button';
import { policyService } from './api.service';

type Citation = {
  clause_id?: string;
  clause_reference?: string;
  clause_text?: string | null;
  document_id?: string;
  page_number?: number | null;
  section_heading?: string | null;
  score?: number | null;
  source?: string;
};

export function AIRegulatoryAssistantPage() {
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState<string | null>(null);
  const [isAuthoritative, setIsAuthoritative] = useState<boolean>(true);
  const [citations, setCitations] = useState<Citation[]>([]);
  const [missing, setMissing] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);

  const ask = async () => {
    if (!question.trim()) return;
    setLoading(true);
    try {
      const data = await policyService.ragQuestion({
        question,
        search_type: 'hybrid',
        limit: 10,
      });
      setAnswer(data.answer);
      setIsAuthoritative(data.is_authoritative);
      setCitations(data.citations as Citation[]);
      setMissing(data.missing_information);
    } catch {
      setAnswer('Error retrieving answer.');
      setCitations([]);
      setMissing([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Policy Intelligence"
        title="AI Regulatory Assistant"
        description={
          "Ask regulatory questions using verified sources. Answers include " +
          "exact clause citations and identify missing information. AI " +
          "suggestions are not authoritative compliance decisions."
        }
      />

      <div className="flex gap-2">
        <input
          type="text"
          placeholder="Ask a regulatory question..."
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyPress={(event) => {
            if (event.key === 'Enter') ask();
          }}
          className="flex-1 px-3 py-2 border rounded-md"
        />
        <Button onClick={ask} disabled={loading}>
          {loading ? 'Asking…' : 'Ask'}
        </Button>
      </div>

      {answer && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2">
            <div className="p-4 border rounded-lg bg-gray-50">
              <h3 className="font-medium mb-2">Answer</h3>
              <p className="text-sm">{answer}</p>
              {!isAuthoritative && (
                <p className="text-sm text-orange-600 mt-2">
                  ⚠ AI-generated suggestion — not an authoritative compliance decision.
                </p>
              )}
            </div>
          </div>

          <div className="lg:col-span-1">
            <div className="p-4 border rounded-lg">
              <h3 className="font-medium mb-2">Citations</h3>
              {citations.length === 0 ? (
                <p className="text-sm text-gray-500">No sources cited.</p>
              ) : (
                <ul className="text-sm space-y-2">
                  {citations.map((c, i) => (
                    <li key={i} className="border-b pb-2 last:border-none">
                      <span className="font-mono text-xs">
                        {c.clause_reference}
                      </span>
                      <p className="text-xs text-circuit-muted mt-1">
                        {(c.clause_text ?? '').slice(0, 150)}…
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}

      {missing.length > 0 && (
        <div className="p-4 border rounded-lg bg-circuit-amber-light">
          <h3 className="font-medium mb-2">Missing Information</h3>
          <ul className="text-sm text-circuit-amber-dark space-y-1">
            {missing.map((m, i) => (
              <li key={i}>• {m}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
