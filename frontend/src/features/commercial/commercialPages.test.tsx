import { screen, waitFor } from '@testing-library/react';
import type { ReactNode } from 'react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { Route, Routes } from 'react-router-dom';
import { renderWithProviders } from '@/test/render';
import { useAuthStore } from '@/stores/authStore';
import * as hooks from '@/features/commercial/useCommercial';
import { QuoteRequestInboxPage } from '@/features/commercial/QuoteRequestInboxPage';
import { OfferComposerPage } from '@/features/commercial/OfferComposerPage';
import { NegotiationHistoryPage } from '@/features/commercial/NegotiationHistoryPage';
import { OfferComparisonPage } from '@/features/commercial/OfferComparisonPage';
import { OrderDetailsPage } from '@/features/commercial/OrderDetailsPage';
import { CommercialTermsPage } from '@/features/commercial/CommercialTermsPage';
import { OrderActivityTimelinePage } from '@/features/commercial/OrderActivityTimelinePage';
import { NotificationsPage } from '@/features/commercial/NotificationsPage';
import {
  availableOrderTransitions,
  offerTotal,
} from '@/features/commercial/types';
import type {
  NotificationEvent,
  OfferRevision,
  Order,
  OrderHistoryEntry,
  QuoteRequest,
} from '@/features/commercial/types';

vi.mock('@/features/commercial/useCommercial', () => ({
  useQuoteInbox: vi.fn(),
  useQuoteRequest: vi.fn(),
  useQuoteOffers: vi.fn(),
  useOrders: vi.fn(),
  useOrder: vi.fn(),
  useOrderHistory: vi.fn(),
  useNotifications: vi.fn(),
  useCreateQuoteRequest: vi.fn(),
  useSubmitQuoteRequest: vi.fn(),
  useCancelQuoteRequest: vi.fn(),
  useCreateOffer: vi.fn(),
  useSubmitOffer: vi.fn(),
  useAcceptOffer: vi.fn(),
  useRejectOffer: vi.fn(),
  useWithdrawOffer: vi.fn(),
  useCounteroffer: vi.fn(),
  useTransitionOrder: vi.fn(),
  useDeliverNotifications: vi.fn(),
}));

const QUOTE_ID = '11111111-1111-4111-8111-111111111111';
const OFFER_ID = '22222222-2222-4222-8222-222222222222';
const ORDER_ID = '33333333-3333-4333-8333-333333333333';
const BUYER_ORG = '44444444-4444-4444-8444-444444444444';
const SELLER_ORG = '55555555-5555-4555-8555-555555555555';

const quote: QuoteRequest = {
  id: QUOTE_ID,
  organisation_id: BUYER_ORG,
  seller_organisation_id: SELLER_ORG,
  supply_listing_id: 'supply-1',
  demand_listing_id: 'demand-1',
  match_result_id: null,
  match_decision_id: null,
  requested_quantity: '100.0000',
  target_price: '900.00',
  currency: 'INR',
  delivery_terms: 'FOB Nagpur',
  requested_delivery_date: '2026-12-31',
  additional_requirements: 'Moisture < 2%',
  expiry_date: new Date(Date.now() + 864000000).toISOString(),
  status: 'SUBMITTED',
  version: 1,
  submitted_at: new Date().toISOString(),
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
};

const offer: OfferRevision = {
  id: OFFER_ID,
  quote_request_id: QUOTE_ID,
  organisation_id: SELLER_ORG,
  revision_number: 1,
  supersedes_revision_id: null,
  status: 'SUBMITTED',
  material_price: '900.00',
  quantity: '100.0000',
  unit: 'TONNE',
  freight: '50.00',
  handling: '10.00',
  taxes: '90.00',
  supplier_contribution: '0.00',
  total_estimated_price: '1050.00',
  currency: 'INR',
  delivery_terms: 'FOB Nagpur',
  validity_days: 7,
  expires_at: new Date(Date.now() + 864000000).toISOString(),
  additional_conditions: 'Payment on delivery terms pending',
  submitted_by_user_id: null,
  submitted_at: new Date().toISOString(),
  accepted_by_user_id: null,
  accepted_at: null,
  version: 1,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
};

const order: Order = {
  id: ORDER_ID,
  organisation_id: BUYER_ORG,
  buyer_organisation_id: BUYER_ORG,
  seller_organisation_id: SELLER_ORG,
  quote_request_id: QUOTE_ID,
  offer_id: OFFER_ID,
  offer_revision_number: 1,
  supply_listing_id: 'supply-1',
  demand_listing_id: 'demand-1',
  material_profile_id: 'profile-1',
  material_profile_version: 'v3',
  assessment_snapshot: { suitability: 'satisfied' },
  evidence_references: [{ source: 'evidence', data: { document_id: 'doc-1' } }],
  compliance_references: [{ source: 'standard', data: { code: 'IS 3812' } }],
  quantity: '100.0000',
  quantity_unit: 'TONNE',
  price_breakdown: {
    material_price: '900.00',
    freight: '50.00',
    handling: '10.00',
    taxes: '90.00',
    supplier_contribution: '0.00',
    total_estimated_price: '1050.00',
    currency: 'INR',
  },
  delivery_terms: 'FOB Nagpur',
  requested_delivery_date: '2026-12-31',
  status: 'ACCEPTED',
  version: 1,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
};

const historyEntry: OrderHistoryEntry = {
  id: 'history-1',
  from_status: 'OFFERED',
  to_status: 'ACCEPTED',
  actor_user_id: 'user-1',
  actor_organisation_id: BUYER_ORG,
  action: 'ACCEPTED',
  metadata: { offer_id: OFFER_ID },
  created_at: new Date().toISOString(),
};

const notification: NotificationEvent = {
  id: 'notif-1',
  organisation_id: BUYER_ORG,
  actor_user_id: null,
  actor_organisation_id: SELLER_ORG,
  type: 'OFFER_SUBMITTED',
  entity_type: 'offer_revision',
  entity_id: OFFER_ID,
  payload: {},
  status: 'PENDING',
  attempts: 0,
  max_attempts: 3,
  last_error: null,
  created_at: new Date().toISOString(),
  sent_at: null,
};

function queryResult<T>(items: T[]) {
  return { items, total: items.length, page: 1, page_size: 20, pages: 1 };
}

function renderRoute(element: ReactNode, route: string, pattern = route) {
  return renderWithProviders(
    <Routes>
      <Route path={pattern} element={element} />
      <Route path="*" element={<div />} />
    </Routes>,
    { route },
  );
}

describe('commercial helpers', () => {
  it('computes offer total from all price components', () => {
    expect(
      offerTotal({
        material_price: '900.00',
        freight: '50.00',
        handling: '10.00',
        taxes: '90.00',
        supplier_contribution: '25.00',
      }),
    ).toBe('1025.00');
  });

  it('restricts order transitions to authorised party roles', () => {
    expect(availableOrderTransitions('ACCEPTED', 'buyer')).toEqual([
      'SCHEDULED',
      'CANCELLED',
      'DISPUTED',
    ]);
    expect(availableOrderTransitions('IN_TRANSIT', 'buyer')).toEqual(['DISPUTED']);
    expect(availableOrderTransitions('CLOSED', 'seller')).toEqual([]);
  });
});

describe('Module F commercial pages', () => {
  beforeEach(() => {
    useAuthStore.setState({
      user: {
        id: 'user-1',
        email: 'buyer@example.com',
        full_name: 'Buyer User',
        role: 'OPERATOR',
        organisation_id: BUYER_ORG,
      } as never,
    });
    vi.mocked(hooks.useQuoteInbox).mockReturnValue({
      data: queryResult([quote]),
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    } as never);
    vi.mocked(hooks.useQuoteRequest).mockReturnValue({
      data: quote,
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    } as never);
    vi.mocked(hooks.useQuoteOffers).mockReturnValue({
      data: [offer],
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    } as never);
    vi.mocked(hooks.useOrder).mockReturnValue({
      data: order,
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    } as never);
    vi.mocked(hooks.useOrderHistory).mockReturnValue({
      data: [historyEntry],
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    } as never);
    vi.mocked(hooks.useNotifications).mockReturnValue({
      data: queryResult([notification]),
      isLoading: false,
      error: null,
      refetch: vi.fn(),
    } as never);
  });

  it('shows received quote requests in the inbox', () => {
    renderRoute(<QuoteRequestInboxPage />, '/commercial/quotes/inbox');
    expect(screen.getByText('Quote Request Inbox')).toBeInTheDocument();
    expect(screen.getByText(/FOB Nagpur/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Compose Offer/ })).toHaveAttribute(
      'href',
      `/commercial/quotes/${QUOTE_ID}/offers/new`,
    );
  });

  it('computes and displays the offer total in the composer', async () => {
    const createOffer = vi.fn().mockResolvedValue({ ...offer, status: 'DRAFT' });
    const submitOffer = vi.fn().mockResolvedValue(offer);
    vi.mocked(hooks.useCreateOffer).mockReturnValue({
      mutateAsync: createOffer,
      isPending: false,
    } as never);
    vi.mocked(hooks.useSubmitOffer).mockReturnValue({
      mutateAsync: submitOffer,
      isPending: false,
    } as never);
    vi.mocked(hooks.useCounteroffer).mockReturnValue({
      mutateAsync: vi.fn(),
      isPending: false,
    } as never);

    renderRoute(
      <OfferComposerPage />,
      `/commercial/quotes/${QUOTE_ID}/offers/new`,
      '/commercial/quotes/:quoteRequestId/offers/new',
    );
    expect(screen.getByText('Total estimated price: 0.00 INR')).toBeInTheDocument();

    const materialPrice = screen.getByLabelText('Material price');
    const freight = screen.getByLabelText('Freight');
    await userEvent.clear(materialPrice);
    await userEvent.clear(freight);
    await userEvent.type(materialPrice, '450');
    await userEvent.type(freight, '25');
    expect(screen.getByText('Total estimated price: 475.00 INR')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: /Create Offer/ }));
    await waitFor(() => expect(createOffer).toHaveBeenCalledTimes(1));
    expect(createOffer.mock.calls[0][0].payload.total_estimated_price).toBe('475.00');
    expect(submitOffer).toHaveBeenCalledWith({ quoteRequestId: QUOTE_ID, offerId: OFFER_ID });
  });

  it('accepts a submitted offer in negotiation history', async () => {
    const acceptOffer = vi.fn().mockResolvedValue(order);
    vi.mocked(hooks.useAcceptOffer).mockReturnValue({
      mutateAsync: acceptOffer,
      isPending: false,
    } as never);
    vi.mocked(hooks.useRejectOffer).mockReturnValue({
      mutateAsync: vi.fn(),
      isPending: false,
    } as never);
    vi.mocked(hooks.useWithdrawOffer).mockReturnValue({
      mutateAsync: vi.fn(),
      isPending: false,
    } as never);
    vi.mocked(hooks.useSubmitOffer).mockReturnValue({
      mutateAsync: vi.fn(),
      isPending: false,
    } as never);

    renderRoute(
      <NegotiationHistoryPage />,
      `/commercial/quotes/${QUOTE_ID}/negotiation`,
      '/commercial/quotes/:quoteRequestId/negotiation',
    );
    expect(screen.getByText('Revision #1')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /Accept & Create Order/ }));
    await waitFor(() => expect(acceptOffer).toHaveBeenCalledWith({
      quoteRequestId: QUOTE_ID,
      offerId: OFFER_ID,
    }));
  });

  it('compares offer revisions side by side', () => {
    renderRoute(
      <OfferComparisonPage />,
      `/commercial/quotes/${QUOTE_ID}/compare`,
      '/commercial/quotes/:quoteRequestId/compare',
    );
    expect(screen.getByText('Total estimated price')).toBeInTheDocument();
    expect(screen.getAllByText('1,050.00 INR').length).toBeGreaterThan(0);
  });

  it('shows only authorised order transitions for the buyer', async () => {
    const transitionOrder = vi.fn().mockResolvedValue({ ...order, status: 'SCHEDULED' });
    vi.mocked(hooks.useTransitionOrder).mockReturnValue({
      mutateAsync: transitionOrder,
      isPending: false,
    } as never);

    renderRoute(
      <OrderDetailsPage />,
      `/commercial/orders/${ORDER_ID}`,
      '/commercial/orders/:orderId',
    );
    expect(screen.getByText('Frozen commercial snapshot')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'SCHEDULED' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'IN TRANSIT' })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'CANCELLED' }));
    await waitFor(() =>
      expect(transitionOrder).toHaveBeenCalledWith({
        orderId: ORDER_ID,
        toStatus: 'CANCELLED',
      }),
    );
  });

  it('renders frozen commercial terms and references', () => {
    renderRoute(
      <CommercialTermsPage />,
      `/commercial/orders/${ORDER_ID}/terms`,
      '/commercial/orders/:orderId/terms',
    );
    expect(screen.getByText('Frozen at acceptance')).toBeInTheDocument();
    expect(screen.getByText('v3')).toBeInTheDocument();
    expect(screen.getByText(/IS 3812/)).toBeInTheDocument();
  });

  it('renders the audited order activity timeline', () => {
    renderRoute(
      <OrderActivityTimelinePage />,
      `/commercial/orders/${ORDER_ID}/activity`,
      '/commercial/orders/:orderId/activity',
    );
    expect(screen.getByText('OFFERED → ACCEPTED · ACCEPTED')).toBeInTheDocument();
    expect(screen.getByText(BUYER_ORG)).toBeInTheDocument();
  });

  it('delivers pending notifications', async () => {
    const deliver = vi.fn().mockResolvedValue({ delivered: 2 });
    vi.mocked(hooks.useDeliverNotifications).mockReturnValue({
      mutateAsync: deliver,
      isPending: false,
    } as never);

    renderRoute(<NotificationsPage />, '/commercial/notifications');
    expect(screen.getByText('OFFER SUBMITTED')).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: /Deliver Pending/ }));
    await waitFor(() => expect(deliver).toHaveBeenCalledWith(100));
    expect(screen.getByText('Delivered 2 pending notification(s).')).toBeInTheDocument();
  });
});
