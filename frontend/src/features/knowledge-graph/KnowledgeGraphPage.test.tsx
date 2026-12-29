import { screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { KnowledgeGraphPage } from '@/features/knowledge-graph/KnowledgeGraphPage';
import { knowledgeGraphService } from '@/features/knowledge-graph/api.service';
import { renderWithProviders } from '@/test/render';

vi.mock('@/features/knowledge-graph/api.service', () => ({
  knowledgeGraphService: {
    nodeTypes: vi.fn(),
    relationshipTypes: vi.fn(),
    listNodes: vi.fn(),
    listRelationships: vi.fn(),
    traverse: vi.fn(),
  },
}));

describe('KnowledgeGraphPage', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    vi.mocked(knowledgeGraphService.nodeTypes).mockResolvedValue([]);
    vi.mocked(knowledgeGraphService.relationshipTypes).mockResolvedValue([]);
    vi.mocked(knowledgeGraphService.listNodes).mockResolvedValue([]);
    vi.mocked(knowledgeGraphService.listRelationships).mockResolvedValue([]);
  });

  it('renders the page title and explorer shell', async () => {
    renderWithProviders(<KnowledgeGraphPage />, { route: '/knowledge-graph' });

    await waitFor(() => {
      expect(screen.getByText('Industrial Knowledge Graph')).toBeInTheDocument();
    });
    expect(screen.getByText('Graph Explorer')).toBeInTheDocument();
  });

  it('loads reference node types on mount', async () => {
    renderWithProviders(<KnowledgeGraphPage />, { route: '/knowledge-graph' });

    await waitFor(() => {
      expect(knowledgeGraphService.nodeTypes).toHaveBeenCalled();
    });
  });

  it('shows an empty state when there are no nodes', async () => {
    renderWithProviders(<KnowledgeGraphPage />, { route: '/knowledge-graph' });

    await waitFor(() => {
      expect(screen.getByText('Select a node to explore its connections')).toBeInTheDocument();
    });
  });
});
