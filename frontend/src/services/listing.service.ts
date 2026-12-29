import { apiClient } from '@/services/api';
import type {
  DemandListingCreateInput,
  DemandListingPublic,
  DemandListingRestricted,
  DemandListingUpdateInput,
  ListingListResponse,
  ListingListParams,
  ListingPauseInput,
  ListingCloseInput,
  ListingRejectInput,
  SupplyListingCreateInput,
  SupplyListingPublic,
  SupplyListingRestricted,
  SupplyListingUpdateInput,
} from '@/types/listing';

export const listingService = {
  // ---------------------------------------------------------------------------
  // Supply listings - public (cross-organisation, published only)
  // ---------------------------------------------------------------------------

  async listPublicSupplyListings(
    params?: ListingListParams
  ): Promise<ListingListResponse<SupplyListingPublic>> {
    const response = await apiClient.get<ListingListResponse<SupplyListingPublic>>(
      '/listings/supply/public',
      { params }
    );
    return response.data;
  },

  async getPublicSupplyListing(listingId: string): Promise<SupplyListingPublic> {
    const response = await apiClient.get<SupplyListingPublic>(
      `/listings/supply/public/${listingId}`
    );
    return response.data;
  },

  // ---------------------------------------------------------------------------
  // Supply listings - owning organisation (restricted fields)
  // ---------------------------------------------------------------------------

  async listMySupplyListings(
    params?: ListingListParams
  ): Promise<SupplyListingRestricted[]> {
    const response = await apiClient.get<SupplyListingRestricted[]>(
      '/listings/supply',
      { params }
    );
    return response.data;
  },

  async getMySupplyListing(listingId: string): Promise<SupplyListingRestricted> {
    const response = await apiClient.get<SupplyListingRestricted>(
      `/listings/supply/${listingId}`
    );
    return response.data;
  },

  async createSupplyListing(
    input: SupplyListingCreateInput
  ): Promise<SupplyListingRestricted> {
    const response = await apiClient.post<SupplyListingRestricted>(
      '/listings/supply',
      input
    );
    return response.data;
  },

  async updateSupplyListing(
    listingId: string,
    input: SupplyListingUpdateInput
  ): Promise<SupplyListingRestricted> {
    const response = await apiClient.patch<SupplyListingRestricted>(
      `/listings/supply/${listingId}`,
      input
    );
    return response.data;
  },

  async submitSupplyListing(listingId: string): Promise<SupplyListingRestricted> {
    const response = await apiClient.post<SupplyListingRestricted>(
      `/listings/supply/${listingId}/submit`,
      {}
    );
    return response.data;
  },

  async publishSupplyListing(listingId: string): Promise<SupplyListingRestricted> {
    const response = await apiClient.post<SupplyListingRestricted>(
      `/listings/supply/${listingId}/publish`,
      {}
    );
    return response.data;
  },

  async pauseSupplyListing(
    listingId: string,
    input: ListingPauseInput
  ): Promise<SupplyListingRestricted> {
    const response = await apiClient.post<SupplyListingRestricted>(
      `/listings/supply/${listingId}/pause`,
      input
    );
    return response.data;
  },

  async resumeSupplyListing(listingId: string): Promise<SupplyListingRestricted> {
    const response = await apiClient.post<SupplyListingRestricted>(
      `/listings/supply/${listingId}/resume`,
      {}
    );
    return response.data;
  },

  async closeSupplyListing(
    listingId: string,
    input: ListingCloseInput
  ): Promise<SupplyListingRestricted> {
    const response = await apiClient.post<SupplyListingRestricted>(
      `/listings/supply/${listingId}/close`,
      input
    );
    return response.data;
  },

  async rejectSupplyListing(
    listingId: string,
    input: ListingRejectInput
  ): Promise<SupplyListingRestricted> {
    const response = await apiClient.post<SupplyListingRestricted>(
      `/listings/supply/${listingId}/reject`,
      input
    );
    return response.data;
  },

  async resubmitSupplyListing(listingId: string): Promise<SupplyListingRestricted> {
    const response = await apiClient.post<SupplyListingRestricted>(
      `/listings/supply/${listingId}/resubmit`,
      {}
    );
    return response.data;
  },

  // ---------------------------------------------------------------------------
  // Demand listings - public (cross-organisation, published only)
  // ---------------------------------------------------------------------------

  async listPublicDemandListings(
    params?: ListingListParams
  ): Promise<ListingListResponse<DemandListingPublic>> {
    const response = await apiClient.get<ListingListResponse<DemandListingPublic>>(
      '/listings/demand/public',
      { params }
    );
    return response.data;
  },

  async getPublicDemandListing(listingId: string): Promise<DemandListingPublic> {
    const response = await apiClient.get<DemandListingPublic>(
      `/listings/demand/public/${listingId}`
    );
    return response.data;
  },

  // ---------------------------------------------------------------------------
  // Demand listings - owning organisation (restricted fields)
  // ---------------------------------------------------------------------------

  async listMyDemandListings(
    params?: ListingListParams
  ): Promise<DemandListingRestricted[]> {
    const response = await apiClient.get<DemandListingRestricted[]>(
      '/listings/demand',
      { params }
    );
    return response.data;
  },

  async getMyDemandListing(listingId: string): Promise<DemandListingRestricted> {
    const response = await apiClient.get<DemandListingRestricted>(
      `/listings/demand/${listingId}`
    );
    return response.data;
  },

  async createDemandListing(
    input: DemandListingCreateInput
  ): Promise<DemandListingRestricted> {
    const response = await apiClient.post<DemandListingRestricted>(
      '/listings/demand',
      input
    );
    return response.data;
  },

  async updateDemandListing(
    listingId: string,
    input: DemandListingUpdateInput
  ): Promise<DemandListingRestricted> {
    const response = await apiClient.patch<DemandListingRestricted>(
      `/listings/demand/${listingId}`,
      input
    );
    return response.data;
  },

  async submitDemandListing(listingId: string): Promise<DemandListingRestricted> {
    const response = await apiClient.post<DemandListingRestricted>(
      `/listings/demand/${listingId}/submit`,
      {}
    );
    return response.data;
  },

  async publishDemandListing(listingId: string): Promise<DemandListingRestricted> {
    const response = await apiClient.post<DemandListingRestricted>(
      `/listings/demand/${listingId}/publish`,
      {}
    );
    return response.data;
  },

  async pauseDemandListing(
    listingId: string,
    input: ListingPauseInput
  ): Promise<DemandListingRestricted> {
    const response = await apiClient.post<DemandListingRestricted>(
      `/listings/demand/${listingId}/pause`,
      input
    );
    return response.data;
  },

  async resumeDemandListing(listingId: string): Promise<DemandListingRestricted> {
    const response = await apiClient.post<DemandListingRestricted>(
      `/listings/demand/${listingId}/resume`,
      {}
    );
    return response.data;
  },

  async closeDemandListing(
    listingId: string,
    input: ListingCloseInput
  ): Promise<DemandListingRestricted> {
    const response = await apiClient.post<DemandListingRestricted>(
      `/listings/demand/${listingId}/close`,
      input
    );
    return response.data;
  },

  async rejectDemandListing(
    listingId: string,
    input: ListingRejectInput
  ): Promise<DemandListingRestricted> {
    const response = await apiClient.post<DemandListingRestricted>(
      `/listings/demand/${listingId}/reject`,
      input
    );
    return response.data;
  },

  async resubmitDemandListing(listingId: string): Promise<DemandListingRestricted> {
    const response = await apiClient.post<DemandListingRestricted>(
      `/listings/demand/${listingId}/resubmit`,
      {}
    );
    return response.data;
  },
};
