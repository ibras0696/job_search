import { useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { monitoringApi } from '@/lib/api/monitoring';
import type {
  MonitoringOverview,
  AgentRunList,
  AiStats,
  LiveEvent,
} from '@/lib/api/monitoring';

const EMPTY_OVERVIEW: MonitoringOverview = {
  clicker: {
    runs_7d: 0,
    sent_today: 0,
    sent_7d: 0,
    success_rate: 0,
    last_run_at: null,
    last_run_status: null,
    top_skip_reasons: {},
  },
  screening: { kept: 0, rejected: 0, keep_rate: 0 },
  ai: {
    calls_today: 0,
    calls_7d: 0,
    ok_rate: 0,
    p50_latency_ms: 0,
    p95_latency_ms: 0,
    tokens_in_7d: 0,
    tokens_out_7d: 0,
    by_task: [],
    top_errors: {},
  },
  session: { status: 'unknown', last_ok_at: null, last_failed_at: null },
};

const EMPTY_RUNS: AgentRunList = { total: 0, runs: [] };

const EMPTY_AI: AiStats = { by_task: [], by_day: [], top_errors: {} };

// GET /monitoring/overview - health tiles. Polls for a live feel.
export function useMonitoringOverview() {
  return useQuery({
    queryKey: ['monitoring', 'overview'],
    queryFn: () =>
      monitoringApi.overview().then((r) => r.data?.data ?? EMPTY_OVERVIEW),
    refetchInterval: 20000,
    staleTime: 15000,
  });
}

// GET /monitoring/runs - agent run history, optionally filtered by kind.
export function useMonitoringRuns(kind?: string) {
  return useQuery({
    queryKey: ['monitoring', 'runs', kind ?? 'all'],
    queryFn: () =>
      monitoringApi
        .runs({ kind, limit: 50 })
        .then((r) => r.data?.data ?? EMPTY_RUNS),
    staleTime: 15000,
  });
}

// GET /monitoring/ai - per-task and per-day AI usage stats.
export function useMonitoringAi() {
  return useQuery({
    queryKey: ['monitoring', 'ai'],
    queryFn: () => monitoringApi.ai().then((r) => r.data?.data ?? EMPTY_AI),
    staleTime: 60000,
  });
}

export function useMonitoringLive(limit = 50) {
  const [events, setEvents] = useState<LiveEvent[]>([]);
  const [connected, setConnected] = useState(false);

  const recent = useQuery({
    queryKey: ['monitoring', 'live', 'recent', limit],
    queryFn: () => monitoringApi.liveRecent(limit).then((r) => r.data?.data ?? []),
    staleTime: 5_000,
  });

  useEffect(() => {
    if (recent.data) setEvents(recent.data.slice(-limit));
  }, [recent.data, limit]);

  useEffect(() => {
    const source = new EventSource('/api/v1/monitoring/live/stream', {
      withCredentials: true,
    });
    source.addEventListener('ready', () => setConnected(true));
    source.addEventListener('open', () => setConnected(true));
    source.addEventListener('error', () => setConnected(false));
    source.addEventListener('live', (event) => {
      try {
        const parsed = JSON.parse((event as MessageEvent).data) as LiveEvent;
        setEvents((prev) => {
          if (prev.some((item) => item.id === parsed.id)) return prev;
          return [...prev, parsed].slice(-limit);
        });
      } catch {
        // Ignore malformed SSE payloads; the next event can still be valid.
      }
    });
    return () => source.close();
  }, [limit]);

  return { events, connected, isLoading: recent.isLoading };
}
