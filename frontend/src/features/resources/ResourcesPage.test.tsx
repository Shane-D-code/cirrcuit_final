import { fireEvent, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { ResourcesPage } from '@/features/resources/ResourcesPage';
import { ingestionService } from '@/services/ingestion.service';
import { renderWithProviders } from '@/test/render';

const PDF_CHECKSUM = 'd'.repeat(64);

const mockUploadResponse = {
  document_id: '11111111-1111-4111-8111-111111111111',
  filename: 'report.pdf',
  detected_format: 'PDF' as const,
  size: 1024,
  checksum: PDF_CHECKSUM,
  upload_status: 'QUEUED' as const,
  processing_job_id: '22222222-2222-4222-8222-222222222222',
  processing_status: 'QUEUED' as const,
};

const mockDocument = {
  id: '11111111-1111-4111-8111-111111111111',
  organisation_id: '33333333-3333-4333-8333-333333333333',
  uploaded_by: '44444444-4444-4444-8444-444444444444',
  uploaded_by_name: 'Ada Lovelace',
  original_filename: 'report.pdf',
  mime_type: 'application/pdf',
  detected_format: 'PDF' as const,
  file_extension: '.pdf',
  file_size_bytes: 1024,
  sha256_checksum: PDF_CHECKSUM,
  status: 'ACTIVE' as const,
  processing_status: 'QUEUED' as const,
  upload_source: 'web_upload',
  document_category: null,
  description: null,
  source_reference: null,
  created_at: '2026-12-21T10:00:00Z',
  updated_at: '2026-12-21T10:00:00Z',
  deleted_at: null,
  latest_job: {
    id: '22222222-2222-4222-8222-222222222222',
    organisation_id: '33333333-3333-4333-8333-333333333333',
    document_id: '11111111-1111-4111-8111-111111111111',
    job_type: 'INGESTION',
    status: 'QUEUED' as const,
    progress_percentage: 0,
    current_stage: 'QUEUED',
    attempt_count: 0,
    max_attempts: 3,
    error_code: null,
    error_message: null,
    duration_ms: null,
    created_at: '2026-12-21T10:00:00Z',
    started_at: null,
    completed_at: null,
    updated_at: '2026-12-21T10:00:00Z',
  },
};

vi.mock('@/services/ingestion.service', () => ({
  ingestionService: {
    uploadDocument: vi.fn(),
    listDocuments: vi.fn(),
    getDocument: vi.fn(),
    downloadDocument: vi.fn(),
    archiveDocument: vi.fn(),
    deleteDocument: vi.fn(),
    listDocumentJobs: vi.fn(),
    listDocumentEvents: vi.fn(),
    getExtraction: vi.fn(),
    getJobStages: vi.fn(),
    getQualityFindings: vi.fn(),
    startExtraction: vi.fn(),
    retryJob: vi.fn(),
    cancelJob: vi.fn(),
    reprocessDocument: vi.fn(),
  },
}));

describe('ResourcesPage', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    vi.mocked(ingestionService.listDocuments).mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 20,
      total_pages: 0,
    });
    vi.mocked(ingestionService.uploadDocument).mockResolvedValue(mockUploadResponse);
    vi.mocked(ingestionService.downloadDocument).mockResolvedValue(
      new Blob([], { type: 'application/pdf' })
    );
    vi.mocked(ingestionService.getJobStages).mockResolvedValue({ items: [], total: 0 });
    vi.mocked(ingestionService.getQualityFindings).mockResolvedValue({ items: [], total: 0 });
    vi.mocked(ingestionService.getExtraction).mockRejectedValue(new Error('No extraction yet'));
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders the Resource Discovery header and upload area', () => {
    renderWithProviders(<ResourcesPage />, { route: '/resources' });

    expect(
      screen.getByRole('heading', { name: 'Resource Discovery' })
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        'Import industrial documents and datasets to begin building structured material intelligence.'
      )
    ).toBeInTheDocument();
    expect(screen.getByLabelText(/Choose files/i)).toBeInTheDocument();
  });

  it('shows an empty library until documents are uploaded', async () => {
    renderWithProviders(<ResourcesPage />, { route: '/resources' });

    await waitFor(() => {
      expect(
        screen.getByText(/No documents yet/i)
      ).toBeInTheDocument();
    });
  });

  it('rejects unsupported file formats before upload', async () => {
    const user = userEvent.setup();
    renderWithProviders(<ResourcesPage />, { route: '/resources' });

    const file = new File(['script'], 'script.exe', { type: 'application/octet-stream' });
    const input = screen.getByLabelText(/Choose files/i);
    fireEvent.change(input, { target: { files: [file] } });

    await user.click(screen.getByRole('button', { name: /Start upload/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/Unsupported file format/i)
      ).toBeInTheDocument();
    });
    expect(ingestionService.uploadDocument).not.toHaveBeenCalled();
  });

  it('rejects files over the size limit before upload', async () => {
    const user = userEvent.setup();
    renderWithProviders(<ResourcesPage />, { route: '/resources' });

    const content = new Uint8Array(11 * 1024 * 1024);
    const file = new File([content], 'big.csv', { type: 'text/csv' });
    const input = screen.getByLabelText(/Choose files/i);
    fireEvent.change(input, { target: { files: [file] } });

    await user.click(screen.getByRole('button', { name: /Start upload/i }));

    await waitFor(() => {
      expect(screen.getByText(/exceeds/i)).toBeInTheDocument();
    });
    expect(ingestionService.uploadDocument).not.toHaveBeenCalled();
  });

  it('uploads a PDF and shows completion feedback', async () => {
    const user = userEvent.setup();
    renderWithProviders(<ResourcesPage />, { route: '/resources' });

    const file = new File(['%PDF-1.4\n%%EOF\n'], 'report.pdf', {
      type: 'application/pdf',
    });
    const input = screen.getByLabelText(/Choose files/i);
    fireEvent.change(input, { target: { files: [file] } });

    await user.click(screen.getByRole('button', { name: /Start upload/i }));

    await waitFor(() => {
      expect(ingestionService.uploadDocument).toHaveBeenCalledTimes(1);
      const call = vi.mocked(ingestionService.uploadDocument).mock.calls[0][0];
      expect(call.name).toBe('report.pdf');
    });

    await waitFor(() => {
      expect(
        screen.getByText(/Registered as report.pdf/i)
      ).toBeInTheDocument();
    });
    expect(ingestionService.listDocuments).toHaveBeenCalled();
  });

  it('loads the document library from the API', async () => {
    vi.mocked(ingestionService.listDocuments).mockResolvedValue({
      items: [mockDocument],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });

    renderWithProviders(<ResourcesPage />, { route: '/resources' });

    await waitFor(() => {
      expect(screen.getByText('report.pdf')).toBeInTheDocument();
    });
    expect(screen.getByText('Ada Lovelace')).toBeInTheDocument();
    expect(screen.getByText('1.00 kB')).toBeInTheDocument();
  });

  it('opens document details from the library', async () => {
    const user = userEvent.setup();
    vi.mocked(ingestionService.listDocuments).mockResolvedValue({
      items: [mockDocument],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });
    vi.mocked(ingestionService.listDocumentEvents).mockResolvedValue([]);

    renderWithProviders(<ResourcesPage />, { route: '/resources' });

    await waitFor(() => {
      expect(screen.getByText('report.pdf')).toBeInTheDocument();
    });
    await user.click(screen.getByText('report.pdf'));

    await waitFor(() => {
      expect(screen.getByText(/Document details/i)).toBeInTheDocument();
    });
    expect(screen.getByText(mockDocument.sha256_checksum)).toBeInTheDocument();
    expect(
      screen.getByText(
        'Scientific content extraction is scheduled for the next processing stage.'
      )
    ).toBeInTheDocument();
  });

  it('downloads a document', async () => {
    const user = userEvent.setup();
    vi.mocked(ingestionService.listDocuments).mockResolvedValue({
      items: [mockDocument],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });
    const clickSpy = vi.spyOn(HTMLAnchorElement.prototype, 'click');
    const createObjectURLStub = vi.fn(() => 'blob:mock');
    const revokeObjectURLStub = vi.fn();
    (URL as unknown as { createObjectURL?: unknown; revokeObjectURL?: unknown }).createObjectURL = createObjectURLStub;
    (URL as unknown as { createObjectURL?: unknown; revokeObjectURL?: unknown }).revokeObjectURL = revokeObjectURLStub;
    vi.mocked(ingestionService.listDocuments).mockResolvedValue({
      items: [mockDocument],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });

    renderWithProviders(<ResourcesPage />, { route: '/resources' });

    await waitFor(() => {
      expect(screen.getByText('report.pdf')).toBeInTheDocument();
    });
    await user.click(screen.getByTitle('Download original'));

    await waitFor(() => {
      expect(ingestionService.downloadDocument).toHaveBeenCalledWith(
        mockDocument.id
      );
    });
    expect(clickSpy).toHaveBeenCalled();
    clickSpy.mockRestore();
    delete (URL as unknown as {
      createObjectURL?: unknown;
      revokeObjectURL?: unknown;
    }).createObjectURL;
    delete (URL as unknown as {
      createObjectURL?: unknown;
      revokeObjectURL?: unknown;
    }).revokeObjectURL;
  });

  it('archives a document and refreshes the library', async () => {
    const user = userEvent.setup();
    vi.mocked(ingestionService.listDocuments).mockResolvedValue({
      items: [mockDocument],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });
    vi.mocked(ingestionService.archiveDocument).mockResolvedValue({
      ...mockDocument,
      status: 'ARCHIVED' as const,
    });

    renderWithProviders(<ResourcesPage />, { route: '/resources' });

    await waitFor(() => {
      expect(screen.getByText('report.pdf')).toBeInTheDocument();
    });
    await user.click(screen.getByTitle('Archive'));

    await waitFor(() => {
      expect(ingestionService.archiveDocument).toHaveBeenCalledWith(
        mockDocument.id
      );
    });
    expect(ingestionService.listDocuments).toHaveBeenCalledTimes(2);
  });

  it('asks for confirmation before deleting a document', async () => {
    const user = userEvent.setup();
    vi.mocked(ingestionService.listDocuments).mockResolvedValue({
      items: [mockDocument],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });
    vi.mocked(ingestionService.deleteDocument).mockResolvedValue(undefined);

    renderWithProviders(<ResourcesPage />, { route: '/resources' });

    await waitFor(() => {
      expect(screen.getByText('report.pdf')).toBeInTheDocument();
    });
    await user.click(screen.getByTitle('Delete'));
    expect(
      screen.getByText(/Delete "report.pdf"?/i)
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Delete' }));

    await waitFor(() => {
      expect(ingestionService.deleteDocument).toHaveBeenCalledWith(
        mockDocument.id
      );
    });
  });

  it('shows an error when archive fails', async () => {
    const user = userEvent.setup();
    vi.mocked(ingestionService.listDocuments).mockResolvedValue({
      items: [mockDocument],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });
    vi.mocked(ingestionService.archiveDocument).mockRejectedValue(
      new Error('archive failed')
    );

    renderWithProviders(<ResourcesPage />, { route: '/resources' });

    await waitFor(() => {
      expect(screen.getByText('report.pdf')).toBeInTheDocument();
    });
    await user.click(screen.getByTitle('Archive'));

    await waitFor(() => {
      expect(screen.getByText(/archive failed/i)).toBeInTheDocument();
    });
  });
});
