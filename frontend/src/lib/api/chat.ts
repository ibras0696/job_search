import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Chat API - wired to:
// POST   /api/v1/chat/conversations
// GET    /api/v1/chat/conversations
// GET    /api/v1/chat/conversations/{id}
// POST   /api/v1/chat/conversations/{id}/messages
// DELETE /api/v1/chat/conversations/{id}
// (Backend uses /chat/conversations based on actual routes; TZ §5.13 says /chat/sessions
//  but the real backend at commit 7b9e280 exposes /chat/conversations.)

export interface ChatConversation {
  id: string;
  title: string;
  context: {
    source_ids: string[];
    resume_id: string | null;
  };
  created_at: string;
  updated_at: string;
}

export type ChatRole = 'user' | 'assistant' | 'tool';

export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: ChatRole;
  content: string;
  tool_calls: Record<string, unknown> | null;
  tool_result: Record<string, unknown> | null;
  created_at: string;
}

export interface ConversationDetail extends ChatConversation {
  messages: ChatMessage[];
}

export interface CreateConversationPayload {
  source_ids?: string[];
  resume_id?: string | null;
}

export interface SendMessagePayload {
  content: string;
}

export const chatApi = {
  create: (payload: CreateConversationPayload) =>
    client.post<ApiResponse<ChatConversation>>('/chat/conversations', payload),

  list: () =>
    client.get<ApiResponse<ChatConversation[]>>('/chat/conversations'),

  get: (id: string) =>
    client.get<ApiResponse<ConversationDetail>>(`/chat/conversations/${id}`),

  sendMessage: (id: string, payload: SendMessagePayload) =>
    client.post<ApiResponse<ChatMessage>>(`/chat/conversations/${id}/messages`, payload),

  remove: (id: string) =>
    client.delete<ApiResponse<null>>(`/chat/conversations/${id}`),
};
