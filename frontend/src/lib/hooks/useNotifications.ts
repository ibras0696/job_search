import { useEffect, useRef } from 'react';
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

// Hook for WS /notifications/ws - live push.
// Connects to the backend WebSocket and invalidates the notifications query on
// each incoming message. Reconnects automatically after 3 s on close/error.
export function useNotificationsWs(): void {
  const qc = useQueryClient();
  const socketRef = useRef<WebSocket | null>(null);
  const reconnectRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    let unmounted = false;

    function connect() {
      if (unmounted) return;

      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const url = `${protocol}//${window.location.host}/api/v1/notifications/ws`;
      const ws = new WebSocket(url);
      socketRef.current = ws;

      ws.onmessage = () => {
        void qc.invalidateQueries({ queryKey: ['notifications'] });
      };

      ws.onclose = () => {
        if (!unmounted) {
          reconnectRef.current = setTimeout(connect, 3000);
        }
      };

      ws.onerror = () => {
        ws.close();
      };
    }

    connect();

    return () => {
      unmounted = true;
      if (reconnectRef.current !== null) {
        clearTimeout(reconnectRef.current);
        reconnectRef.current = null;
      }
      if (socketRef.current) {
        socketRef.current.onclose = null;
        socketRef.current.close();
        socketRef.current = null;
      }
    };
  }, [qc]);
}
