import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Notifications API wired to:
// GET  /api/v1/notifications
// GET  /api/v1/notifications/unread-count
// POST /api/v1/notifications/{id}/read
// POST /api/v1/notifications/read-all
// WS   /api/v1/ws/ (real-time push)

export type NotificationType = 'application' | 'ai' | 'system';
export type NotificationTone = 'ok' | 'ac' | 'wn' | 'sy';

export interface Notification {
  id: string;
  type: NotificationType;
  title: string;
  body: string;
  is_read: boolean;
  link: string | null;
  created_at: string;
}

export interface NotificationPage {
  items: Notification[];
  total: number;
  unread_count: number;
}

export interface UnreadCount {
  unread_count: number;
}

export const notificationsApi = {
  list: (params?: { page?: number; page_size?: number; unread_only?: boolean }) =>
    client.get<ApiResponse<NotificationPage>>('/notifications', { params }),

  unreadCount: () =>
    client.get<ApiResponse<UnreadCount>>('/notifications/unread-count'),

  markRead: (id: string) =>
    client.post<ApiResponse<{ ok: boolean }>>(`/notifications/${id}/read`),

  readAll: () =>
    client.post<ApiResponse<{ ok: boolean }>>('/notifications/read-all'),
};
