import { apiClient } from '@/services/api';
import type {
  CommercialListParams,
  NotificationEvent,
  OfferCounterofferInput,
  OfferCreateInput,
  OfferRevision,
  Order,
  OrderHistoryEntry,
  OrderStatus,
  PaginatedResponse,
  QuoteRequest,
  QuoteRequestCreateInput,
} from '@/features/commercial/types';

export const commercialService = {
  // -- Quote requests ---------------------------------------------------------

  async listSentQuotes(
    params: CommercialListParams = {},
  ): Promise<PaginatedResponse<QuoteRequest>> {
    const response = await apiClient.get<PaginatedResponse<QuoteRequest>>('/quotes', {
      params,
    });
    return response.data;
  },

  async listQuoteInbox(
    params: CommercialListParams = {},
  ): Promise<PaginatedResponse<QuoteRequest>> {
    const response = await apiClient.get<PaginatedResponse<QuoteRequest>>(
      '/quotes/inbox',
      { params },
    );
    return response.data;
  },

  async getQuoteRequest(quoteRequestId: string): Promise<QuoteRequest> {
    const response = await apiClient.get<QuoteRequest>(`/quotes/${quoteRequestId}`);
    return response.data;
  },

  async createQuoteRequest(payload: QuoteRequestCreateInput): Promise<QuoteRequest> {
    const response = await apiClient.post<QuoteRequest>('/quotes', payload);
    return response.data;
  },

  async submitQuoteRequest(quoteRequestId: string): Promise<QuoteRequest> {
    const response = await apiClient.post<QuoteRequest>(
      `/quotes/${quoteRequestId}/submit`,
      {},
    );
    return response.data;
  },

  async cancelQuoteRequest(
    quoteRequestId: string,
    reason?: string,
  ): Promise<QuoteRequest> {
    const response = await apiClient.post<QuoteRequest>(
      `/quotes/${quoteRequestId}/cancel`,
      { reason: reason ?? null },
    );
    return response.data;
  },

  // -- Offers -----------------------------------------------------------------

  async listOffers(quoteRequestId: string): Promise<OfferRevision[]> {
    const response = await apiClient.get<OfferRevision[]>(
      `/quotes/${quoteRequestId}/offers`,
    );
    return response.data;
  },

  async getOffer(quoteRequestId: string, offerId: string): Promise<OfferRevision> {
    const response = await apiClient.get<OfferRevision>(
      `/quotes/${quoteRequestId}/offers/${offerId}`,
    );
    return response.data;
  },

  async createOffer(
    quoteRequestId: string,
    payload: OfferCreateInput,
  ): Promise<OfferRevision> {
    const response = await apiClient.post<OfferRevision>(
      `/quotes/${quoteRequestId}/offers`,
      payload,
    );
    return response.data;
  },

  async submitOffer(
    quoteRequestId: string,
    offerId: string,
  ): Promise<OfferRevision> {
    const response = await apiClient.post<OfferRevision>(
      `/quotes/${quoteRequestId}/offers/${offerId}/submit`,
      {},
    );
    return response.data;
  },

  async acceptOffer(
    quoteRequestId: string,
    offerId: string,
    idempotencyKey?: string,
  ): Promise<Order> {
    const response = await apiClient.post<Order>(
      `/quotes/${quoteRequestId}/offers/${offerId}/accept`,
      idempotencyKey ? { idempotency_key: idempotencyKey } : {},
    );
    return response.data;
  },

  async rejectOffer(
    quoteRequestId: string,
    offerId: string,
    reason?: string,
  ): Promise<OfferRevision> {
    const response = await apiClient.post<OfferRevision>(
      `/quotes/${quoteRequestId}/offers/${offerId}/reject`,
      { reason: reason ?? null },
    );
    return response.data;
  },

  async withdrawOffer(
    quoteRequestId: string,
    offerId: string,
    reason?: string,
  ): Promise<OfferRevision> {
    const response = await apiClient.post<OfferRevision>(
      `/quotes/${quoteRequestId}/offers/${offerId}/withdraw`,
      { reason: reason ?? null },
    );
    return response.data;
  },

  async counteroffer(
    quoteRequestId: string,
    offerId: string,
    payload: OfferCounterofferInput,
  ): Promise<OfferRevision> {
    const response = await apiClient.post<OfferRevision>(
      `/quotes/${quoteRequestId}/offers/${offerId}/counteroffer`,
      payload,
    );
    return response.data;
  },

  // -- Orders -----------------------------------------------------------------

  async listOrders(
    params: CommercialListParams = {},
  ): Promise<PaginatedResponse<Order>> {
    const response = await apiClient.get<PaginatedResponse<Order>>('/orders', {
      params,
    });
    return response.data;
  },

  async getOrder(orderId: string): Promise<Order> {
    const response = await apiClient.get<Order>(`/orders/${orderId}`);
    return response.data;
  },

  async transitionOrder(
    orderId: string,
    toStatus: OrderStatus,
    comment?: string,
  ): Promise<Order> {
    const response = await apiClient.post<Order>(`/orders/${orderId}/transition`, {
      to_status: toStatus,
      comment: comment ?? null,
    });
    return response.data;
  },

  async getOrderHistory(orderId: string): Promise<OrderHistoryEntry[]> {
    const response = await apiClient.get<OrderHistoryEntry[]>(
      `/orders/${orderId}/history`,
    );
    return response.data;
  },

  // -- Notifications ----------------------------------------------------------

  async listNotifications(
    params: CommercialListParams = {},
  ): Promise<PaginatedResponse<NotificationEvent>> {
    const response = await apiClient.get<PaginatedResponse<NotificationEvent>>(
      '/notifications',
      { params },
    );
    return response.data;
  },

  async deliverNotifications(limit = 100): Promise<{ delivered: number }> {
    const response = await apiClient.post<{ delivered: number }>(
      '/notifications/deliver',
      {},
      { params: { limit } },
    );
    return response.data;
  },
};
