import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { credentialsApi } from '@/lib/api/credentials';
import type { CreateCredentialPayload } from '@/lib/api/credentials';

// Hook for GET /api/v1/credentials -- list of all user credentials (source + llm).
export function useCredentials() {
  return useQuery({
    queryKey: ['credentials'],
    queryFn: () => credentialsApi.list().then((r) => r.data),
  });
}

// Hook for POST /api/v1/credentials/{id}/test -- test a credential's validity.
export function useTestCredential() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => credentialsApi.test(id).then((r) => r.data?.data ?? null),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['credentials'] }),
  });
}

// Hook for POST /api/v1/credentials -- add a new credential.
export function useCreateCredential() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: CreateCredentialPayload) =>
      credentialsApi.create(data).then((r) => r.data?.data ?? null),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['credentials'] }),
  });
}

// Hook for DELETE /api/v1/credentials/{id}.
export function useDeleteCredential() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => credentialsApi.remove(id).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['credentials'] }),
  });
}
