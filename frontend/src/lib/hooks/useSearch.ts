import { useMutation } from '@tanstack/react-query';
import { searchApi } from '@/lib/api/search';
import type { SearchPayload, SearchResult } from '@/lib/api/search';

// Search is a side-effectful, body-carrying call (AI scoring), so it is a
// mutation rather than a query. The component holds the returned result.
export function useSearch() {
  return useMutation<SearchResult, unknown, SearchPayload>({
    mutationFn: async (payload) => {
      const res = await searchApi.run(payload);
      if (!res.data.ok || !res.data.data) {
        throw new Error(res.data.error?.message ?? 'Search failed');
      }
      return res.data.data;
    },
  });
}
