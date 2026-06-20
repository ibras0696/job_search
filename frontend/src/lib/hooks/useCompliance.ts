import { useMutation, useQuery } from '@tanstack/react-query';
import { complianceApi } from '@/lib/api/compliance';
import type { ConsentPayload } from '@/lib/api/compliance';

// Hooks for compliance / 152-FZ (design/app/policy.html, TZ section 5.12).
// Access payload via .data on the returned ApiResponse envelope.

export function usePolicy() {
  return useQuery({
    queryKey: ['compliance', 'policy'],
    queryFn: () => complianceApi.getPolicy().then((r) => r.data),
    staleTime: 60 * 60 * 1000,
  });
}

export function useRecordConsent() {
  return useMutation({
    mutationFn: (payload: ConsentPayload) =>
      complianceApi.recordConsent(payload).then((r) => r.data),
  });
}

export function useRequestExport() {
  return useMutation({
    mutationFn: () => complianceApi.requestExport().then((r) => r.data),
  });
}

export function useRequestErase() {
  return useMutation({
    mutationFn: () => complianceApi.requestErase().then((r) => r.data),
  });
}
