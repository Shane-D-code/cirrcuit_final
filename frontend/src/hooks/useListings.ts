import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { listingService } from '@/services/listing.service';
import type {
  DemandListingCreateInput,
  DemandListingRestricted,
  DemandListingUpdateInput,
  ListingListParams,
  ListingPauseInput,
  ListingCloseInput,
  ListingRejectInput,
  SupplyListingCreateInput,
  SupplyListingRestricted,
  SupplyListingUpdateInput,
} from '@/types/listing';

// ---------------------------------------------------------------------------
// Supply listing queries
// ---------------------------------------------------------------------------

export function usePublicSupplyListings(params?: ListingListParams) {
  return useQuery({
    queryKey: ['supply-listings', 'public', params],
    queryFn: () => listingService.listPublicSupplyListings(params),
    staleTime: 60_000,
  });
}

export function usePublicSupplyListing(listingId: string) {
  return useQuery({
    queryKey: ['supply-listing', 'public', listingId],
    queryFn: () => listingService.getPublicSupplyListing(listingId),
    enabled: !!listingId,
  });
}

export function useMySupplyListings(params?: ListingListParams) {
  return useQuery({
    queryKey: ['supply-listings', 'mine', params],
    queryFn: () => listingService.listMySupplyListings(params),
    staleTime: 60_000,
  });
}

export function useMySupplyListing(listingId: string) {
  return useQuery({
    queryKey: ['supply-listing', 'mine', listingId],
    queryFn: () => listingService.getMySupplyListing(listingId),
    enabled: !!listingId,
  });
}

export function useCreateSupplyListing() {
  const queryClient = useQueryClient();

  return useMutation<
    SupplyListingRestricted,
    Error,
    SupplyListingCreateInput
  >({
    mutationFn: listingService.createSupplyListing,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['supply-listings'] });
    },
  });
}

export function useUpdateSupplyListing() {
  const queryClient = useQueryClient();

  return useMutation<
    SupplyListingRestricted,
    Error,
    { listingId: string; input: SupplyListingUpdateInput }
  >({
    mutationFn: ({ listingId, input }) =>
      listingService.updateSupplyListing(listingId, input),
    onSuccess: (_, { listingId }) => {
      queryClient.invalidateQueries({ queryKey: ['supply-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['supply-listing', 'mine', listingId],
      });
      queryClient.invalidateQueries({
        queryKey: ['supply-listing', 'public', listingId],
      });
    },
  });
}

export function useSubmitSupplyListing() {
  const queryClient = useQueryClient();

  return useMutation<
    SupplyListingRestricted,
    Error,
    string
  >({
    mutationFn: listingService.submitSupplyListing,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['supply-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['supply-listing', 'mine', data.id],
      });
    },
  });
}

export function usePublishSupplyListing() {
  const queryClient = useQueryClient();

  return useMutation<
    SupplyListingRestricted,
    Error,
    string
  >({
    mutationFn: listingService.publishSupplyListing,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['supply-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['supply-listing', 'mine', data.id],
      });
      queryClient.invalidateQueries({
        queryKey: ['supply-listing', 'public', data.id],
      });
    },
  });
}

export function usePauseSupplyListing() {
  const queryClient = useQueryClient();

  return useMutation<
    SupplyListingRestricted,
    Error,
    { listingId: string; input: ListingPauseInput }
  >({
    mutationFn: ({ listingId, input }) =>
      listingService.pauseSupplyListing(listingId, input),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['supply-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['supply-listing', 'mine', data.id],
      });
    },
  });
}

export function useResumeSupplyListing() {
  const queryClient = useQueryClient();

  return useMutation<
    SupplyListingRestricted,
    Error,
    string
  >({
    mutationFn: listingService.resumeSupplyListing,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['supply-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['supply-listing', 'mine', data.id],
      });
      queryClient.invalidateQueries({
        queryKey: ['supply-listing', 'public', data.id],
      });
    },
  });
}

export function useCloseSupplyListing() {
  const queryClient = useQueryClient();

  return useMutation<
    SupplyListingRestricted,
    Error,
    { listingId: string; input: ListingCloseInput }
  >({
    mutationFn: ({ listingId, input }) =>
      listingService.closeSupplyListing(listingId, input),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['supply-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['supply-listing', 'mine', data.id],
      });
    },
  });
}

export function useRejectSupplyListing() {
  const queryClient = useQueryClient();

  return useMutation<
    SupplyListingRestricted,
    Error,
    { listingId: string; input: ListingRejectInput }
  >({
    mutationFn: ({ listingId, input }) =>
      listingService.rejectSupplyListing(listingId, input),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['supply-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['supply-listing', 'mine', data.id],
      });
    },
  });
}

export function useResubmitSupplyListing() {
  const queryClient = useQueryClient();

  return useMutation<
    SupplyListingRestricted,
    Error,
    string
  >({
    mutationFn: listingService.resubmitSupplyListing,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['supply-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['supply-listing', 'mine', data.id],
      });
    },
  });
}

// ---------------------------------------------------------------------------
// Demand listing queries
// ---------------------------------------------------------------------------

export function usePublicDemandListings(params?: ListingListParams) {
  return useQuery({
    queryKey: ['demand-listings', 'public', params],
    queryFn: () => listingService.listPublicDemandListings(params),
    staleTime: 60_000,
  });
}

export function usePublicDemandListing(listingId: string) {
  return useQuery({
    queryKey: ['demand-listing', 'public', listingId],
    queryFn: () => listingService.getPublicDemandListing(listingId),
    enabled: !!listingId,
  });
}

export function useMyDemandListings(params?: ListingListParams) {
  return useQuery({
    queryKey: ['demand-listings', 'mine', params],
    queryFn: () => listingService.listMyDemandListings(params),
    staleTime: 60_000,
  });
}

export function useMyDemandListing(listingId: string) {
  return useQuery({
    queryKey: ['demand-listing', 'mine', listingId],
    queryFn: () => listingService.getMyDemandListing(listingId),
    enabled: !!listingId,
  });
}

export function useCreateDemandListing() {
  const queryClient = useQueryClient();

  return useMutation<
    DemandListingRestricted,
    Error,
    DemandListingCreateInput
  >({
    mutationFn: listingService.createDemandListing,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['demand-listings'] });
    },
  });
}

export function useUpdateDemandListing() {
  const queryClient = useQueryClient();

  return useMutation<
    DemandListingRestricted,
    Error,
    { listingId: string; input: DemandListingUpdateInput }
  >({
    mutationFn: ({ listingId, input }) =>
      listingService.updateDemandListing(listingId, input),
    onSuccess: (_, { listingId }) => {
      queryClient.invalidateQueries({ queryKey: ['demand-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['demand-listing', 'mine', listingId],
      });
      queryClient.invalidateQueries({
        queryKey: ['demand-listing', 'public', listingId],
      });
    },
  });
}

export function useSubmitDemandListing() {
  const queryClient = useQueryClient();

  return useMutation<
    DemandListingRestricted,
    Error,
    string
  >({
    mutationFn: listingService.submitDemandListing,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['demand-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['demand-listing', 'mine', data.id],
      });
    },
  });
}

export function usePublishDemandListing() {
  const queryClient = useQueryClient();

  return useMutation<
    DemandListingRestricted,
    Error,
    string
  >({
    mutationFn: listingService.publishDemandListing,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['demand-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['demand-listing', 'mine', data.id],
      });
      queryClient.invalidateQueries({
        queryKey: ['demand-listing', 'public', data.id],
      });
    },
  });
}

export function usePauseDemandListing() {
  const queryClient = useQueryClient();

  return useMutation<
    DemandListingRestricted,
    Error,
    { listingId: string; input: ListingPauseInput }
  >({
    mutationFn: ({ listingId, input }) =>
      listingService.pauseDemandListing(listingId, input),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['demand-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['demand-listing', 'mine', data.id],
      });
    },
  });
}

export function useResumeDemandListing() {
  const queryClient = useQueryClient();

  return useMutation<
    DemandListingRestricted,
    Error,
    string
  >({
    mutationFn: listingService.resumeDemandListing,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['demand-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['demand-listing', 'mine', data.id],
      });
      queryClient.invalidateQueries({
        queryKey: ['demand-listing', 'public', data.id],
      });
    },
  });
}

export function useCloseDemandListing() {
  const queryClient = useQueryClient();

  return useMutation<
    DemandListingRestricted,
    Error,
    { listingId: string; input: ListingCloseInput }
  >({
    mutationFn: ({ listingId, input }) =>
      listingService.closeDemandListing(listingId, input),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['demand-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['demand-listing', 'mine', data.id],
      });
    },
  });
}

export function useRejectDemandListing() {
  const queryClient = useQueryClient();

  return useMutation<
    DemandListingRestricted,
    Error,
    { listingId: string; input: ListingRejectInput }
  >({
    mutationFn: ({ listingId, input }) =>
      listingService.rejectDemandListing(listingId, input),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['demand-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['demand-listing', 'mine', data.id],
      });
    },
  });
}

export function useResubmitDemandListing() {
  const queryClient = useQueryClient();

  return useMutation<
    DemandListingRestricted,
    Error,
    string
  >({
    mutationFn: listingService.resubmitDemandListing,
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['demand-listings'] });
      queryClient.invalidateQueries({
        queryKey: ['demand-listing', 'mine', data.id],
      });
    },
  });
}
