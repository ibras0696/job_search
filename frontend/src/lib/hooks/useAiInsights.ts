import { useMutation } from '@tanstack/react-query';
import { aiInsightsApi } from '@/lib/api/aiInsights';
import type { VacancyInsightsRequest } from '@/lib/api/aiInsights';

export function useVacancyInsights() {
  return useMutation({
    mutationFn: (data: VacancyInsightsRequest) =>
      aiInsightsApi.vacancyInsights(data).then((r) => r.data),
  });
}
