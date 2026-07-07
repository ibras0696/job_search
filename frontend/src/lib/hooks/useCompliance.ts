import { useQuery } from '@tanstack/react-query';
import { complianceApi } from '@/lib/api/compliance';

// Hook for GET /compliance/audit
export function useComplianceAudit() {
  return useQuery({
    queryKey: ['compliance', 'audit'],
    queryFn: () => complianceApi.listAudit().then((r) => r.data),
    staleTime: 2 * 60 * 1000,
  });
}
