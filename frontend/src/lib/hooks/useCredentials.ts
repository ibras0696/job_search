import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { credentialsApi } from '@/lib/api/credentials';
import type { CreateCredentialPayload, ImportOpenAiPayload } from '@/lib/api/credentials';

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

// Hook for POST /api/v1/credentials/import-openai -- parse pasted OpenAI JSON.
export function useImportOpenAiCredential() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: ImportOpenAiPayload) =>
      credentialsApi.importOpenAi(data).then((r) => r.data?.data ?? null),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['credentials'] }),
  });
}

export function useStartOpenAiAccount() {
  return useMutation({
    mutationFn: () => credentialsApi.startOpenAiAccount().then((r) => r.data?.data ?? null),
  });
}

export function useImportOpenAiAccount() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { raw: string; is_default?: boolean }) =>
      credentialsApi.importOpenAiAccount(data).then((r) => r.data?.data ?? null),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['credentials'] }),
  });
}

export function usePollOpenAiAccount() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { device_code: string; user_code?: string; is_default?: boolean }) =>
      credentialsApi.pollOpenAiAccount(data).then((r) => r.data?.data ?? null),
    onSuccess: (cred) => {
      if (cred) void qc.invalidateQueries({ queryKey: ['credentials'] });
    },
  });
}

export function useUpdateCredential() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Parameters<typeof credentialsApi.update>[1] }) =>
      credentialsApi.update(id, data).then((r) => r.data?.data ?? null),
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
