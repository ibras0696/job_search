import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { settingsApi } from '@/lib/api/settings';
import type { UpdateProfilePayload } from '@/lib/api/settings';

// Hook for GET /api/v1/users/me - fetch current user profile.

export function useMe() {
  return useQuery({
    queryKey: ['users', 'me'],
    queryFn: () => settingsApi.getMe().then((r) => r.data),
    staleTime: 5 * 60 * 1000,
  });
}

// Hook for PATCH /api/v1/users/me - update display_name etc.

export function useUpdateMe() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: UpdateProfilePayload) =>
      settingsApi.updateMe(data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['users', 'me'] }),
  });
}
