import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { autopilotApi } from '@/lib/api/autopilot';
import type {
  AutopilotRunPayload,
  AutopilotRunResult,
  AutopilotSettings,
  UpdateAutopilotSettingsPayload,
} from '@/lib/api/autopilot';

export function useAutopilotSettings() {
  return useQuery({
    queryKey: ['autopilot', 'settings'],
    queryFn: async () => {
      const res = await autopilotApi.settings();
      if (!res.data.ok || !res.data.data) {
        throw new Error(res.data.error?.message ?? 'Autopilot settings failed');
      }
      return res.data.data;
    },
    staleTime: 30 * 1000,
  });
}

export function useUpdateAutopilotSettings() {
  const qc = useQueryClient();
  return useMutation<AutopilotSettings, unknown, UpdateAutopilotSettingsPayload>({
    mutationFn: async (payload) => {
      const res = await autopilotApi.updateSettings(payload);
      if (!res.data.ok || !res.data.data) {
        throw new Error(res.data.error?.message ?? 'Autopilot settings update failed');
      }
      return res.data.data;
    },
    onSuccess: (data) => {
      qc.setQueryData(['autopilot', 'settings'], data);
      void qc.invalidateQueries({ queryKey: ['autopilot', 'status'] });
      void qc.invalidateQueries({ queryKey: ['monitoring'] });
    },
  });
}

export function useAutopilotStatus() {
  return useQuery({
    queryKey: ['autopilot', 'status'],
    queryFn: async () => {
      const res = await autopilotApi.status();
      if (!res.data.ok || !res.data.data) {
        throw new Error(res.data.error?.message ?? 'Autopilot status failed');
      }
      return res.data.data;
    },
    staleTime: 15 * 1000,
  });
}

export function useAutopilotLog() {
  return useQuery({
    queryKey: ['autopilot', 'log'],
    queryFn: async () => {
      const res = await autopilotApi.log();
      if (!res.data.ok || !res.data.data) {
        throw new Error(res.data.error?.message ?? 'Autopilot log failed');
      }
      return res.data.data;
    },
    staleTime: 15 * 1000,
  });
}

export function useRunAutopilot() {
  const qc = useQueryClient();
  return useMutation<AutopilotRunResult, unknown, AutopilotRunPayload>({
    mutationFn: async (payload) => {
      const res = await autopilotApi.run(payload);
      if (!res.data.ok || !res.data.data) {
        throw new Error(res.data.error?.message ?? 'Autopilot run failed');
      }
      return res.data.data;
    },
    onSuccess: (_data, payload) => {
      void qc.invalidateQueries({ queryKey: ['autopilot', 'settings'] });
      void qc.invalidateQueries({ queryKey: ['autopilot', 'status'] });
      void qc.invalidateQueries({ queryKey: ['monitoring'] });
      if (payload.mode === 'preview') return;
      void qc.invalidateQueries({ queryKey: ['applications', 'list'] });
      void qc.invalidateQueries({ queryKey: ['applications', 'funnel'] });
      void qc.invalidateQueries({ queryKey: ['autopilot', 'log'] });
    },
  });
}
