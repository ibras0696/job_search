import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { notificationsApi } from '@/lib/api/notifications';

// Hook for GET /api/v1/notifications - paginated notification feed.

export function useNotifications(params?: { page?: number; page_size?: number; unread_only?: boolean }) {
  return useQuery({
    queryKey: ['notifications', params],
    queryFn: () => notificationsApi.list(params).then((r) => r.data),
    staleTime: 30 * 1000,
  });
}

// Hook for GET /api/v1/notifications/unread-count.

export function useUnreadCount() {
  return useQuery({
    queryKey: ['notifications', 'unread-count'],
    queryFn: () => notificationsApi.unreadCount().then((r) => r.data),
    refetchInterval: 60 * 1000,
    staleTime: 30 * 1000,
  });
}

// Hook for POST /api/v1/notifications/{id}/read.

export function useMarkRead() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => notificationsApi.markRead(id).then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['notifications'] });
    },
  });
}

// Hook for POST /api/v1/notifications/read-all.

export function useReadAll() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => notificationsApi.readAll().then((r) => r.data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['notifications'] });
    },
  });
}
