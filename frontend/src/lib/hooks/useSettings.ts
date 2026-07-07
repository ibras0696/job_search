import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { settingsApi } from '@/lib/api/settings';
import type { ChangePasswordPayload, UpdateProfilePayload } from '@/lib/api/settings';

export function useMe() {
  return useQuery({
    queryKey: ['users', 'me'],
    queryFn: () => settingsApi.getMe().then((r) => r.data),
    staleTime: 5 * 60 * 1000,
  });
}

export function useUpdateMe() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: UpdateProfilePayload) =>
      settingsApi.updateMe(data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['users', 'me'] }),
  });
}

export function useChangePassword() {
  return useMutation({
    mutationFn: (data: ChangePasswordPayload) =>
      settingsApi.changePassword(data).then((r) => r.data),
  });
}

export function useDeleteMe() {
  return useMutation({
    mutationFn: () => settingsApi.deleteMe().then((r) => r.data),
  });
}
