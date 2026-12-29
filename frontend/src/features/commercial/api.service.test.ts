import { beforeEach, describe, expect, it, vi } from 'vitest';
import { apiClient } from '@/services/api';
import { commercialService } from '@/features/commercial/api.service';

vi.mock('@/services/api', () => ({
  apiClient: {
    get: vi.fn(),
    post: vi.fn(),
  },
}));

describe('commercialService', () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it('lists the seller quote inbox with status params', async () => {
    const page = { items: [], total: 0, page: 1, page_size: 20, pages: 0 };
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: page });
    expect(await commercialService.listQuoteInbox({ status: 'SUBMITTED' })).toEqual(page);
    expect(apiClient.get).toHaveBeenCalledWith('/quotes/inbox', {
      params: { status: 'SUBMITTED' },
    });
  });

  it('creates and submits structured offers', async () => {
    const offer = { id: 'offer-1', status: 'DRAFT' };
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: offer });
    const payload = {
      material_price: '900.00',
      quantity: '100.0000',
      unit: 'TONNE' as const,
      total_estimated_price: '900.00',
      currency: 'INR',
    };
    expect(await commercialService.createOffer('quote-1', payload)).toEqual(offer);
    expect(apiClient.post).toHaveBeenCalledWith('/quotes/quote-1/offers', payload);

    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: { ...offer, status: 'SUBMITTED' } });
    await commercialService.submitOffer('quote-1', 'offer-1');
    expect(apiClient.post).toHaveBeenCalledWith('/quotes/quote-1/offers/offer-1/submit', {});
  });

  it('accepts an offer with an optional idempotency key', async () => {
    const order = { id: 'order-1', status: 'ACCEPTED' };
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: order });
    expect(
      await commercialService.acceptOffer('quote-1', 'offer-1', 'idem-1'),
    ).toEqual(order);
    expect(apiClient.post).toHaveBeenCalledWith(
      '/quotes/quote-1/offers/offer-1/accept',
      { idempotency_key: 'idem-1' },
    );
  });

  it('posts order lifecycle transitions with to_status', async () => {
    const order = { id: 'order-1', status: 'SCHEDULED' };
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: order });
    expect(await commercialService.transitionOrder('order-1', 'SCHEDULED', 'Confirmed')).toEqual(
      order,
    );
    expect(apiClient.post).toHaveBeenCalledWith('/orders/order-1/transition', {
      to_status: 'SCHEDULED',
      comment: 'Confirmed',
    });
  });

  it('lists order history and delivers pending notifications', async () => {
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [{ id: 'h-1' }] });
    expect(await commercialService.getOrderHistory('order-1')).toEqual([{ id: 'h-1' }]);
    expect(apiClient.get).toHaveBeenCalledWith('/orders/order-1/history');

    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: { delivered: 3 } });
    expect(await commercialService.deliverNotifications(50)).toEqual({ delivered: 3 });
    expect(apiClient.post).toHaveBeenCalledWith(
      '/notifications/deliver',
      {},
      { params: { limit: 50 } },
    );
  });
});
