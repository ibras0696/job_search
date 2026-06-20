import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { interviewApi } from '@/lib/api/interview';
import type { CreateSessionPayload, AnswerPayload } from '@/lib/api/interview';

// Hook for GET /api/v1/interview/sessions.

export function useInterviewSessions() {
  return useQuery({
    queryKey: ['interview', 'sessions'],
    queryFn: () => interviewApi.listSessions().then((r) => r.data),
    staleTime: 2 * 60 * 1000,
  });
}

// Hook for GET /api/v1/interview/sessions/{id}.

export function useInterviewSession(id: string | null) {
  return useQuery({
    queryKey: ['interview', 'session', id],
    queryFn: () => interviewApi.getSession(id!).then((r) => r.data),
    enabled: id !== null,
    staleTime: 60 * 1000,
  });
}

// Hook for POST /api/v1/interview/sessions - start a new session.

export function useCreateInterviewSession() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: CreateSessionPayload) =>
      interviewApi.createSession(data).then((r) => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['interview', 'sessions'] }),
  });
}

// Hook for POST /api/v1/interview/sessions/{id}/answer - submit answer and receive feedback.

export function useSubmitAnswer(sessionId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: AnswerPayload) =>
      interviewApi.submitAnswer(sessionId, data).then((r) => r.data),
    onSuccess: () =>
      qc.invalidateQueries({ queryKey: ['interview', 'session', sessionId] }),
  });
}
