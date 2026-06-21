import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { interviewApi } from '@/lib/api/interview';
import type { PrepPayload, FeedbackPayload } from '@/lib/api/interview';

// Hook for GET /interview/sessions
export function useInterviewSessions() {
  return useQuery({
    queryKey: ['interview', 'sessions'],
    queryFn: () => interviewApi.listSessions().then((r) => r.data),
    staleTime: 2 * 60 * 1000,
  });
}

// Hook for GET /interview/sessions/{id}
export function useInterviewSession(id: string | null) {
  return useQuery({
    queryKey: ['interview', 'session', id],
    queryFn: () => interviewApi.getSession(id!).then((r) => r.data),
    enabled: id !== null,
    staleTime: 60 * 1000,
  });
}

// Hook for POST /interview/prep - start a new prep session
export function usePrepInterview() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: PrepPayload) =>
      interviewApi.prep(data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['interview', 'sessions'] }),
  });
}

// Hook for POST /interview/sessions/{id}/feedback
export function useSubmitFeedback(sessionId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: FeedbackPayload) =>
      interviewApi.submitFeedback(sessionId, data).then((r) => r.data),
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: ['interview', 'session', sessionId] }),
  });
}
