import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { notificationsApi } from '@/lib/api/notifications';

// Hook for GET /notifications - flat list
export function useNotifications() {
  return useQuery({
    queryKey: ['notifications', 'list'],
    queryFn: () => notificationsApi.list().then((r) => r.data),
    staleTime: 30 * 1000,
  });
}

// Hook for GET /notifications/unread-count -> {count}
export function useUnreadCount() {
  return useQuery({
    queryKey: ['notifications', 'unread-count'],
    queryFn: () => notificationsApi.unreadCount().then((r) => r.data),
    refetchInterval: 60 * 1000,
    staleTime: 30 * 1000,
  });
}

// Hook for POST /notifications/{id}/read
export function useMarkRead() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => notificationsApi.markRead(id).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['notifications'] });
    },
  });
}

// Hook for POST /notifications/read-all -> {count}
export function useReadAll() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => notificationsApi.readAll().then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['notifications'] });
    },
  });
}
