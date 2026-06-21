import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Notifications API - wired to live contract in API_CONTRACT.md:
// GET  /notifications                -> [{id,type,title,body,payload,is_read,created_at}]
// GET  /notifications/unread-count   -> {count}
// POST /notifications/{id}/read      -> notification
// POST /notifications/read-all       -> {count}

export type NotificationType =
  | 'moderation.new'
  | 'moderation.decided'
  | 'application.status_changed'
  | 'ai.task_done'
  | 'system.alert';

export interface Notification {
  id: string;
  type: NotificationType;
  title: string;
  body: string;
  payload: Record<string, unknown> | null;
  is_read: boolean;
  created_at: string;
}

export interface UnreadCount {
  count: number;
}

export interface ReadAllResult {
  count: number;
}

export const notificationsApi = {
  list: () =>
    client.get<ApiResponse<Notification[]>>('/notifications'),

  unreadCount: () =>
    client.get<ApiResponse<UnreadCount>>('/notifications/unread-count'),

  markRead: (id: string) =>
    client.post<ApiResponse<Notification>>(`/notifications/${id}/read`),

  readAll: () =>
    client.post<ApiResponse<ReadAllResult>>('/notifications/read-all'),
};
