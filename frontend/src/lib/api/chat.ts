import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Chat API - wired to live contract in API_CONTRACT.md:
// GET    /chat/conversations          -> [{id,title,message_count,resume_id}]
// POST   /chat/conversations          REQ {title,resume_id?} -> {id,title,messages:[{id,role,content}]}
// GET    /chat/conversations/{id}     -> {id,title,messages:[{id,role,content}]}
// PATCH  /chat/conversations/{id}     REQ {title?,resume_id?,clear_resume?} -> {id,title,...}
// POST   /chat/conversations/{id}/messages  REQ {content} -> {id,role,content} (assistant reply)
// DELETE /chat/conversations/{id}     -> {}

export interface ChatConversationSummary {
  id: string;
  title: string;
  message_count: number;
  resume_id: string | null;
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
  resume_id?: string;
}

export interface UpdateConversationPayload {
  title?: string;
  resume_id?: string | null;
  clear_resume?: boolean;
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

  update: (id: string, data: UpdateConversationPayload) =>
    client.patch<ApiResponse<ConversationDetail>>(`/chat/conversations/${id}`, data),

  sendMessage: (id: string, payload: SendMessagePayload) =>
    client.post<ApiResponse<ChatMessage>>(`/chat/conversations/${id}/messages`, payload),

  remove: (id: string) =>
    client.delete<ApiResponse<Record<string, never>>>(`/chat/conversations/${id}`),
};
