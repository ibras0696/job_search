import { useMutation } from '@tanstack/react-query';
import { searchApi } from '@/lib/api/search';
import type { SearchPayload, SearchResult } from '@/lib/api/search';

// Search is a side-effectful, body-carrying call (AI scoring), so it is a
// mutation rather than a query. The component holds the returned result.
export function useSearch() {
  return useMutation<SearchResult, unknown, SearchPayload>({
    mutationFn: async (payload) => {
      try {
        const res = await searchApi.run(payload);
        if (!res.data.ok || !res.data.data) {
          throw new Error(res.data.error?.message ?? 'Search failed');
        }
        return res.data.data;
      } catch (err) {
        // A non-2xx response makes axios throw before the .data.ok check above
        // runs, with a generic "Request failed with status code N" message -
        // pull the real backend reason out of the envelope when present.
        const response = (err as { response?: { data?: { error?: { message?: string } | null } } })?.response;
        const backendMessage = response?.data?.error?.message;
        if (backendMessage) throw new Error(backendMessage);
        throw err;
      }
    },
  });
}
