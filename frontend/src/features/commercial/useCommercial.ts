import {
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query';
import { commercialService } from '@/features/commercial/api.service';
import type {
  CommercialListParams,
  OfferCounterofferInput,
  OfferCreateInput,
  OrderStatus,
  QuoteRequestCreateInput,
} from '@/features/commercial/types';

const qk = {
  sentQuotes: (params?: CommercialListParams) => ['commercial', 'sent-quotes', params],
  quoteInbox: (params?: CommercialListParams) => ['commercial', 'quote-inbox', params],
  quote: (id: string) => ['commercial', 'quote', id],
  offers: (id: string) => ['commercial', 'offers', id],
  orders: (params?: CommercialListParams) => ['commercial', 'orders', params],
  order: (id: string) => ['commercial', 'order', id],
  orderHistory: (id: string) => ['commercial', 'order-history', id],
  notifications: (params?: CommercialListParams) => ['commercial', 'notifications', params],
};

export function useSentQuotes(params?: CommercialListParams) {
  return useQuery({
    queryKey: qk.sentQuotes(params),
    queryFn: () => commercialService.listSentQuotes(params),
    staleTime: 30_000,
  });
}

export function useQuoteInbox(params?: CommercialListParams) {
  return useQuery({
    queryKey: qk.quoteInbox(params),
    queryFn: () => commercialService.listQuoteInbox(params),
    staleTime: 30_000,
  });
}

export function useQuoteRequest(quoteRequestId: string) {
  return useQuery({
    queryKey: qk.quote(quoteRequestId),
    queryFn: () => commercialService.getQuoteRequest(quoteRequestId),
    enabled: Boolean(quoteRequestId),
    staleTime: 30_000,
  });
}

export function useQuoteOffers(quoteRequestId: string) {
  return useQuery({
    queryKey: qk.offers(quoteRequestId),
    queryFn: () => commercialService.listOffers(quoteRequestId),
    enabled: Boolean(quoteRequestId),
    staleTime: 30_000,
  });
}

export function useOrders(params?: CommercialListParams) {
  return useQuery({
    queryKey: qk.orders(params),
    queryFn: () => commercialService.listOrders(params),
    staleTime: 30_000,
  });
}

export function useOrder(orderId: string) {
  return useQuery({
    queryKey: qk.order(orderId),
    queryFn: () => commercialService.getOrder(orderId),
    enabled: Boolean(orderId),
    staleTime: 30_000,
  });
}

export function useOrderHistory(orderId: string) {
  return useQuery({
    queryKey: qk.orderHistory(orderId),
    queryFn: () => commercialService.getOrderHistory(orderId),
    enabled: Boolean(orderId),
    staleTime: 30_000,
  });
}

export function useNotifications(params?: CommercialListParams) {
  return useQuery({
    queryKey: qk.notifications(params),
    queryFn: () => commercialService.listNotifications(params),
    staleTime: 15_000,
  });
}

function useCommercialMutation<TVariables, TResult>(
  mutationFn: (variables: TVariables) => Promise<TResult>,
  invalidate: (queryClient: ReturnType<typeof useQueryClient>) => void,
) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: () => invalidate(queryClient),
  });
}

function invalidateAll(queryClient: ReturnType<typeof useQueryClient>) {
  queryClient.invalidateQueries({ queryKey: ['commercial'] });
}

export function useCreateQuoteRequest() {
  return useCommercialMutation<QuoteRequestCreateInput, Awaited<ReturnType<typeof commercialService.createQuoteRequest>>>(
    (payload) => commercialService.createQuoteRequest(payload),
    invalidateAll,
  );
}

export function useSubmitQuoteRequest() {
  return useCommercialMutation<string, Awaited<ReturnType<typeof commercialService.submitQuoteRequest>>>(
    (quoteRequestId) => commercialService.submitQuoteRequest(quoteRequestId),
    invalidateAll,
  );
}

export function useCancelQuoteRequest() {
  return useCommercialMutation<
    { quoteRequestId: string; reason?: string },
    Awaited<ReturnType<typeof commercialService.cancelQuoteRequest>>
  >(({ quoteRequestId, reason }) =>
    commercialService.cancelQuoteRequest(quoteRequestId, reason), invalidateAll);
}

export function useCreateOffer() {
  return useCommercialMutation<
    { quoteRequestId: string; payload: OfferCreateInput },
    Awaited<ReturnType<typeof commercialService.createOffer>>
  >(({ quoteRequestId, payload }) =>
    commercialService.createOffer(quoteRequestId, payload), invalidateAll);
}

export function useSubmitOffer() {
  return useCommercialMutation<
    { quoteRequestId: string; offerId: string },
    Awaited<ReturnType<typeof commercialService.submitOffer>>
  >(({ quoteRequestId, offerId }) =>
    commercialService.submitOffer(quoteRequestId, offerId), invalidateAll);
}

export function useAcceptOffer() {
  return useCommercialMutation<
    { quoteRequestId: string; offerId: string; idempotencyKey?: string },
    Awaited<ReturnType<typeof commercialService.acceptOffer>>
  >(({ quoteRequestId, offerId, idempotencyKey }) =>
    commercialService.acceptOffer(quoteRequestId, offerId, idempotencyKey), invalidateAll);
}

export function useRejectOffer() {
  return useCommercialMutation<
    { quoteRequestId: string; offerId: string; reason?: string },
    Awaited<ReturnType<typeof commercialService.rejectOffer>>
  >(({ quoteRequestId, offerId, reason }) =>
    commercialService.rejectOffer(quoteRequestId, offerId, reason), invalidateAll);
}

export function useWithdrawOffer() {
  return useCommercialMutation<
    { quoteRequestId: string; offerId: string; reason?: string },
    Awaited<ReturnType<typeof commercialService.withdrawOffer>>
  >(({ quoteRequestId, offerId, reason }) =>
    commercialService.withdrawOffer(quoteRequestId, offerId, reason), invalidateAll);
}

export function useCounteroffer() {
  return useCommercialMutation<
    { quoteRequestId: string; offerId: string; payload: OfferCounterofferInput },
    Awaited<ReturnType<typeof commercialService.counteroffer>>
  >(({ quoteRequestId, offerId, payload }) =>
    commercialService.counteroffer(quoteRequestId, offerId, payload), invalidateAll);
}

export function useTransitionOrder() {
  return useCommercialMutation<
    { orderId: string; toStatus: OrderStatus; comment?: string },
    Awaited<ReturnType<typeof commercialService.transitionOrder>>
  >(({ orderId, toStatus, comment }) =>
    commercialService.transitionOrder(orderId, toStatus, comment), invalidateAll);
}

export function useDeliverNotifications() {
  return useCommercialMutation<number | undefined, { delivered: number }>(
    (limit) => commercialService.deliverNotifications(limit),
    invalidateAll,
  );
}
