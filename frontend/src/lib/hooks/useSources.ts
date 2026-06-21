import { useQuery } from '@tanstack/react-query';
import { sourcesApi } from '@/lib/api/sources';

// Hook for GET /api/v1/sources -- static catalog of job platforms.
export function useSources() {
  return useQuery({
    queryKey: ['sources'],
    queryFn: () => sourcesApi.list().then((r) => r.data?.data ?? []),
    staleTime: 10 * 60 * 1000, // catalog is static; cache for 10 min
  });
}
