import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { hhWebApi } from '@/lib/api/hhWeb';
import type { HhApplyPayload, ImportHhSessionPayload } from '@/lib/api/hhWeb';

// Hooks for hh_web (reverse-engineered hh.ru session). All return ApiResponse<T>
// envelopes - access payload via .data?.data.

const CHATS_KEY = ['hh-web', 'chats'] as const;

export function useImportHhSession() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: ImportHhSessionPayload) =>
      hhWebApi.importSession(payload).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['credentials'] });
      void qc.invalidateQueries({ queryKey: CHATS_KEY });
    },
  });
}

export function useHhResumes(enabled: boolean) {
  return useQuery({
    queryKey: ['hh-web', 'resumes'],
    queryFn: () => hhWebApi.listResumes().then((r) => r.data),
    enabled,
    staleTime: 60 * 1000,
  });
}

export function useSelectHhResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (resumeHash: string) => hhWebApi.selectResume(resumeHash).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['credentials'] });
    },
  });
}

export function useDeleteHhResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (resumeHash: string) => hhWebApi.deleteResume(resumeHash).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['hh-web', 'resumes'] });
      void qc.invalidateQueries({ queryKey: ['credentials'] });
    },
  });
}

export function useHhChats(enabled: boolean) {
  return useQuery({
    queryKey: CHATS_KEY,
    queryFn: () => hhWebApi.listChats().then((r) => r.data),
    enabled,
    staleTime: 15 * 1000,
  });
}

export function useHhChat(id: string | null) {
  return useQuery({
    queryKey: ['hh-web', 'chat', id],
    queryFn: () => hhWebApi.getChat(id!).then((r) => r.data),
    enabled: !!id,
    staleTime: 10 * 1000,
  });
}

export function useSendHhMessage(chatId: string | null) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (text: string) => {
      if (!chatId) throw new Error('No active chat');
      return hhWebApi.sendMessage(chatId, text).then((r) => r.data);
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['hh-web', 'chat', chatId] });
      void qc.invalidateQueries({ queryKey: CHATS_KEY });
    },
  });
}

export function useHhApply() {
  return useMutation({
    mutationFn: (payload: HhApplyPayload) => hhWebApi.apply(payload).then((r) => r.data),
  });
}
