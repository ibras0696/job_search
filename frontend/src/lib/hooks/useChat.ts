import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { chatApi } from '@/lib/api/chat';
import type { CreateConversationPayload, SendMessagePayload, UpdateConversationPayload } from '@/lib/api/chat';

// Hooks for AI-chat. All hooks return ApiResponse<T> envelopes.
// Access payload via .data?.data (envelope -> payload).

const CONV_KEY = ['chat', 'conversations'] as const;

export function useConversations() {
  return useQuery({
    queryKey: CONV_KEY,
    queryFn: () => chatApi.list().then((r) => r.data),
    staleTime: 30 * 1000,
  });
}

export function useConversation(id: string | null) {
  return useQuery({
    queryKey: ['chat', 'conversation', id],
    queryFn: () => chatApi.get(id!).then((r) => r.data),
    enabled: !!id,
    staleTime: 10 * 1000,
  });
}

export function useCreateConversation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateConversationPayload) =>
      chatApi.create(payload).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: CONV_KEY });
    },
  });
}

export function useUpdateConversation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateConversationPayload }) =>
      chatApi.update(id, data).then((r) => r.data),
    onSuccess: (_result, { id }) => {
      void qc.invalidateQueries({ queryKey: CONV_KEY });
      void qc.invalidateQueries({ queryKey: ['chat', 'conversation', id] });
    },
  });
}

export function useSendMessage(conversationId: string | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: SendMessagePayload) => {
      if (!conversationId) throw new Error('No active conversation');
      return chatApi.sendMessage(conversationId, payload).then((r) => r.data);
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['chat', 'conversation', conversationId] });
    },
  });
}

export function useDeleteConversation() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => chatApi.remove(id).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: CONV_KEY });
    },
  });
}
