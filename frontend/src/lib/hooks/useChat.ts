import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { chatApi } from '@/lib/api/chat';
import type { CreateConversationPayload, SendMessagePayload } from '@/lib/api/chat';

// Hooks for AI-chat (TZ section 5.13, design/app/chat.html).
// All hooks return ApiResponse<T> envelopes - access payload via .data (never .length/.map on the hook result).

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
