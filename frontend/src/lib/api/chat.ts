import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Chat API - wired to live contract in API_CONTRACT.md:
// GET    /chat/conversations          -> [{id,title,message_count}]
// POST   /chat/conversations          REQ {title} -> {id,title,messages:[{id,role,content}]}
// GET    /chat/conversations/{id}     -> {id,title,messages:[{id,role,content}]}
// POST   /chat/conversations/{id}/messages  REQ {content} -> {id,role,content} (assistant reply)
// DELETE /chat/conversations/{id}     -> {}

export interface ChatConversationSummary {
  id: string;
  title: string;
  message_count: number;
}

export type ChatRole = 'user' | 'assistant';

export interface ChatMessage {
  id: string;
  role: ChatRole;
  content: string;
}

export interface ConversationDetail {
  id: string;
  title: string;
  messages: ChatMessage[];
}

export interface CreateConversationPayload {
  title: string;
}

export interface SendMessagePayload {
  content: string;
}

export const chatApi = {
  list: () =>
    client.get<ApiResponse<ChatConversationSummary[]>>('/chat/conversations'),

  create: (payload: CreateConversationPayload) =>
    client.post<ApiResponse<ConversationDetail>>('/chat/conversations', payload),

  get: (id: string) =>
    client.get<ApiResponse<ConversationDetail>>(`/chat/conversations/${id}`),

  sendMessage: (id: string, payload: SendMessagePayload) =>
    client.post<ApiResponse<ChatMessage>>(`/chat/conversations/${id}/messages`, payload),

  remove: (id: string) =>
    client.delete<ApiResponse<Record<string, never>>>(`/chat/conversations/${id}`),
};
