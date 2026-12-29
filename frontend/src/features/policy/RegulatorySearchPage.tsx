import { useState } from 'react';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { Button } from '@/components/ui/Button';
import { policyService } from './api.service';

type SearchResult = {
  clause_id?: string;
  clause_reference?: string;
  clause_type?: string;
  source?: string;
  score?: number | null;
};

export function RegulatorySearchPage() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);

  const search = async () => {
    if (!query.trim()) return;
    setLoading(true);
    try {
      const data = await policyService.retrieve({
        query,
        search_type: 'hybrid',
        limit: 20,
      });
      setResults(data as SearchResult[]);
    } catch {
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Policy Intelligence"
        title="Regulatory Search"
        description={
          "Semantic and full-text search over verified regulatory sources. " +
          "Results include clause-level citations with provenance."
        }
      />

      <div className="flex gap-2">
        <input
          type="text"
          placeholder="Search regulatory clauses..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyPress={(event) => {
            if (event.key === 'Enter') search();
          }}
          className="flex-1 px-3 py-2 border rounded-md"
        />
        <Button onClick={search} disabled={loading}>
          {loading ? 'Searching…' : 'Search'}
        </Button>
      </div>

      {results.length === 0 && query.trim() ? (
        <div className="text-center py-10 text-gray-500">
          No results found.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="pb-3 font-medium text-gray-500">Clause</th>
                <th className="pb-3 font-medium text-gray-500">Type</th>
                <th className="pb-3 font-medium text-gray-500">Source</th>
                <th className="pb-3 font-medium text-gray-500">Score</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {results.map((r) => (
                <tr key={r.clause_id} className="cursor-pointer hover:bg-gray-50">
                  <td className="py-3">{r.clause_reference}</td>
                  <td className="py-3">{r.clause_type}</td>
                  <td className="py-3">{r.source}</td>
                  <td className="py-3">
                    {r.score !== undefined && r.score !== null
                      ? r.score.toFixed(3)
                      : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
