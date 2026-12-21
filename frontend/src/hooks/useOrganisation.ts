import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { organisationService } from '@/services/organisation.service';
import type { Organisation, OrganisationUpdatePayload } from '@/types';

export function useMyOrganisation() {
  return useQuery({
    queryKey: ['organisation', 'me'],
    queryFn: organisationService.getMyOrganisation,
    staleTime: 60_000,
    retry: 1,
  });
}

export function useUpdateOrganisation() {
  const queryClient = useQueryClient();

  return useMutation<Organisation, unknown, OrganisationUpdatePayload>({
    mutationFn: organisationService.updateMyOrganisation,
    onSuccess: (organisation) => {
      queryClient.setQueryData(['organisation', 'me'], organisation);
      void queryClient.invalidateQueries({ queryKey: ['audit-events'] });
    },
  });
}
