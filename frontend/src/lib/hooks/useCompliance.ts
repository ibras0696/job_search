import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { complianceApi } from '@/lib/api/compliance';
import type { ConsentPayload, ConsentType } from '@/lib/api/compliance';

// Hook for GET /compliance/consents
export function useConsents() {
  return useQuery({
    queryKey: ['compliance', 'consents'],
    queryFn: () => complianceApi.listConsents().then((r) => r.data),
    staleTime: 5 * 60 * 1000,
  });
}

// Hook for POST /compliance/consents
export function useUpsertConsent() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: ConsentPayload) =>
      complianceApi.upsertConsent(payload).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['compliance', 'consents'] }),
  });
}

// Hook for POST /compliance/consents/{consent_type}/revoke
export function useRevokeConsent() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (consent_type: ConsentType) =>
      complianceApi.revokeConsent(consent_type).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['compliance', 'consents'] }),
  });
}

// Hook for GET /compliance/audit
export function useComplianceAudit() {
  return useQuery({
    queryKey: ['compliance', 'audit'],
    queryFn: () => complianceApi.listAudit().then((r) => r.data),
    staleTime: 2 * 60 * 1000,
  });
}
