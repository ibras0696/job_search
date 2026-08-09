import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { webSessionsApi } from '@/lib/api/webSessions';
import type { ConnectWebSessionPayload } from '@/lib/api/webSessions';

// Connect a cookie-session source (hh_web / superjob) from a pasted curl.
export function useConnectWebSession(source: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: ConnectWebSessionPayload) =>
      webSessionsApi.connect(source, payload).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['credentials'] });
      void qc.invalidateQueries({ queryKey: ['sj', 'resumes'] });
      void qc.invalidateQueries({ queryKey: ['sj', 'chats'] });
    },
  });
}

export function useSuperjobResumes(enabled: boolean) {
  return useQuery({
    queryKey: ['sj', 'resumes'],
    queryFn: () => webSessionsApi.superjobResumes().then((r) => r.data),
    enabled,
  });
}

export function useSelectSuperjobResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (resumeId: string) =>
      webSessionsApi.superjobSelectResume(resumeId).then((r) => r.data),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['credentials'] }),
  });
}

// Chat hooks - same signatures the hh chat hooks expose, so SessionMessenger
// renders both sources with one component.
export function useSuperjobChats(enabled: boolean) {
  return useQuery({
    queryKey: ['sj', 'chats'],
    queryFn: () => webSessionsApi.superjobChats().then((r) => r.data),
    enabled,
  });
}

export function useSuperjobChat(chatId: string | null) {
  return useQuery({
    queryKey: ['sj', 'chats', chatId],
    queryFn: () => webSessionsApi.superjobChat(chatId as string).then((r) => r.data),
    enabled: !!chatId,
  });
}

export function useSendSuperjobMessage(chatId: string | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (text: string) =>
      webSessionsApi.superjobSendMessage(chatId as string, text).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['sj', 'chats', chatId] });
      void qc.invalidateQueries({ queryKey: ['sj', 'chats'] });
    },
  });
}
