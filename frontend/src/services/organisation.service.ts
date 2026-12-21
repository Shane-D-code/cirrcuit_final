import { apiClient } from '@/services/api';
import type { Organisation, OrganisationUpdatePayload } from '@/types';

export const organisationService = {
  async getMyOrganisation(): Promise<Organisation> {
    const response = await apiClient.get<Organisation>('/organisations/me');
    return response.data;
  },

  async updateMyOrganisation(payload: OrganisationUpdatePayload): Promise<Organisation> {
    const response = await apiClient.patch<Organisation>('/organisations/me', payload);
    return response.data;
  },
};
