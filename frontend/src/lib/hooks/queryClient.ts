import { QueryClient } from '@tanstack/react-query';

// Shared TanStack Query client. Business hooks (useApplications, useSources...)
// are added per feature in later sprints.
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});
