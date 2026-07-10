import { Fragment, useState } from 'react';
import type { ReactNode } from 'react';
import { PageHeader } from '@/components/PageHeader';
import { Card, Skeleton } from '@/components/ui';
import {
  useMonitoringAi,
  useMonitoringLive,
  useMonitoringOverview,
  useMonitoringRuns,
} from '@/lib/hooks/useMonitoring';
import type { AgentRun, AiDayPoint, AiTaskStat, LiveEvent, SessionHealth } from '@/lib/api/monitoring';

// MonitoringPage - live health of the autonomous agents: auto-apply clicker,
// AI screening/cover-letter agent, and status-sync/session health.
// GET /monitoring/overview, /monitoring/runs

// ─── Label maps (RU) ─────────────────────────────────────────────────────────

const SKIP_REASON_LABELS: Record<string, string> = {
  not_relevant: 'ИИ: не подходит',
  duplicate: 'Дубликат (уже откликался)',
  already_applied: 'Уже откликался на hh',
  daily_limit: 'Дневной лимит',
  requires_test: 'Требует тест/анкету',
  anti_bot: 'Антибот hh / сессия',
  apply_rejected: 'Площадка отклонила',
  source_apply_failed: 'Отказ площадки',
  hh_web_apply_failed: 'Ошибка hh при отклике',
  llm_unreachable: 'ИИ недоступен',
  ai_limit_input: 'Лимит ИИ (символы)',
  unknown_source: 'Неизвестный источник',
  source_not_readable: 'Источник не читается',
  source_not_applyable: 'Нет автоотклика',
};

const TASK_LABELS: Record<string, string> = {
  vacancy_screening: 'Отбор вакансий',
  cover_letter: 'Сопроводительное',
  autopilot_cover: 'Сопроводительное',
  resume_analyze: 'Анализ резюме',
  resume_structure: 'Сборка резюме',
  chat: 'Чат',
  interview: 'Интервью',
};

const KIND_LABELS: Record<string, string> = {
  autopilot_scan: 'Авто-скан',
  autopilot_manual: 'Ручной запуск',
  status_sync: 'Синхронизация',
};

const RUN_STATUS: Record<string, { cls: string; label: string }> = {
  ok: { cls: 'badge-green', label: 'OK' },
  partial: { cls: 'badge-warn', label: 'Частично' },
  failed: { cls: 'badge-red', label: 'Ошибка' },
  empty: { cls: 'badge-faint', label: 'Пусто' },
};

const SESSION_PILL: Record<SessionHealth['status'], { cls: string; label: string }> = {
  ok: { cls: 'badge-green', label: 'Активна' },
  expired: { cls: 'badge-red', label: 'Истекла' },
  unknown: { cls: 'badge-faint', label: 'Нет данных' },
};

const RUN_FILTERS: { label: string; kind?: string }[] = [
  { label: 'Все', kind: undefined },
  { label: 'Авто-скан', kind: 'autopilot_scan' },
  { label: 'Ручной', kind: 'autopilot_manual' },
  { label: 'Синхронизация', kind: 'status_sync' },
];

const LIVE_KIND_LABELS: Record<string, string> = {
  ai: 'AI',
  autopilot: 'Автопилот',
};

const LIVE_STAGE_LABELS: Record<string, string> = {
  context: 'Контекст',
  dedupe: 'Дубли',
  finished: 'Готово',
  llm_blocked: 'AI заблокирован',
  llm_done: 'AI готов',
  llm_failed: 'AI ошибка',
  llm_started: 'AI старт',
  screening_done: 'Отбор готов',
  screening_result: 'AI отбор',
  screening_started: 'AI читает',
  screening_unavailable: 'AI недоступен',
  search_done: 'Поиск готов',
  send_done: 'Отправлено',
  send_queue: 'Очередь',
  send_skipped: 'Пропуск',
  send_started: 'Отклик',
  source_result: 'Источник',
  source_search: 'Поиск',
  started: 'Старт',
};

// ─── Helpers ─────────────────────────────────────────────────────────────────

const pct = (x: number): number => Math.round((x ?? 0) * 100);

function skipLabel(code: string): string {
  return SKIP_REASON_LABELS[code] ?? code;
}

function taskLabel(code: string): string {
  return TASK_LABELS[code] ?? code;
}

function formatTs(x: string | null): string {
  if (!x) return '—';
  const d = new Date(x);
  if (Number.isNaN(d.getTime())) return '—';
  return d.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function formatTime(x: string): string {
  const d = new Date(x);
  if (Number.isNaN(d.getTime())) return '—';
  return d.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

function statusPill(status: string): { cls: string; label: string } {
  return RUN_STATUS[status] ?? { cls: 'badge-faint', label: status || '—' };
}

function asNumberRecord(v: unknown): Record<string, number> {
  if (v && typeof v === 'object' && !Array.isArray(v)) {
    const out: Record<string, number> = {};
    for (const [k, val] of Object.entries(v as Record<string, unknown>)) {
      if (typeof val === 'number') out[k] = val;
    }
    return out;
  }
  return {};
}

function asStringArray(v: unknown): string[] {
  if (Array.isArray(v)) return v.filter((x): x is string => typeof x === 'string');
  return [];
}

function asNumber(v: unknown): number | null {
  return typeof v === 'number' ? v : null;
}

function liveLevelStyle(level: string): { dot: string; text: string } {
  if (level === 'error') return { dot: 'var(--danger)', text: 'var(--danger)' };
  if (level === 'warn') return { dot: 'var(--warn)', text: 'var(--ink)' };
  return { dot: 'var(--accent)', text: 'var(--ink)' };
}

// ─── Health tile ─────────────────────────────────────────────────────────────

function HealthTile({
  label,
  value,
  sub,
  footer,
  delay = 0,
}: {
  label: string;
  value: ReactNode;
  sub?: ReactNode;
  footer?: ReactNode;
  delay?: number;
}) {
  return (
    <div className="an-kpi" style={{ animationDelay: `${delay}ms` }}>
      <div className="an-kpi-inner">
        <div className="an-kpi-l">{label}</div>
        <div className="an-kpi-v mono">{value}</div>
        {sub != null && <div className="an-kpi-d mono nt">{sub}</div>}
        {footer != null && (
          <div
            className="mono"
            style={{ fontSize: 11, color: 'var(--muted)', marginTop: 6, lineHeight: 1.4 }}
          >
            {footer}
          </div>
        )}
      </div>
    </div>
  );
}

function TilesSkeleton() {
  return (
    <div className="an-kpis">
      {[0, 1, 2, 3].map((i) => (
        <div key={i} className="an-kpi">
          <div
            className="an-kpi-inner"
            style={{ display: 'flex', flexDirection: 'column', gap: 10 }}
          >
            <Skeleton height={11} width="60%" />
            <Skeleton height={32} width="45%" />
            <Skeleton height={11} width="70%" />
          </div>
        </div>
      ))}
    </div>
  );
}

// ─── Skip-reason bars ────────────────────────────────────────────────────────

function SkipReasons({ reasons }: { reasons: Record<string, number> }) {
  const entries = Object.entries(reasons)
    .filter(([, n]) => n > 0)
    .sort((a, b) => b[1] - a[1]);

  if (entries.length === 0) {
    return (
      <div style={{ padding: '20px 0', color: 'var(--muted)', fontSize: 13, textAlign: 'center' }}>
        Нет пропусков
      </div>
    );
  }

  const max = Math.max(...entries.map(([, n]) => n), 1);

  return (
    <div style={{ marginTop: 4 }}>
      {entries.map(([code, n]) => (
        <div key={code} className="an-barrow">
          <span className="an-barlbl">{skipLabel(code)}</span>
          <div className="an-bartrack">
            <div className="an-barfill" style={{ width: `${Math.round((n / max) * 100)}%` }}>
              {n}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

// ─── AI by-task table ────────────────────────────────────────────────────────

function AiByTask({
  tasks,
  topErrors,
}: {
  tasks: AiTaskStat[];
  topErrors: Record<string, number>;
}) {
  const errorEntries = Object.entries(topErrors).filter(([, n]) => n > 0);

  if (tasks.length === 0) {
    return (
      <div style={{ padding: '20px 0', color: 'var(--muted)', fontSize: 13, textAlign: 'center' }}>
        Пока нет вызовов ИИ
      </div>
    );
  }

  return (
    <>
      <div style={{ overflowX: 'auto' }}>
        <table className="an-runs">
          <thead>
            <tr>
              <th>Задача</th>
              <th className="num">Вызовов</th>
              <th className="num">Успех</th>
              <th className="num">p50/p95 мс</th>
              <th className="num">Токены in/out</th>
            </tr>
          </thead>
          <tbody>
            {tasks.map((t) => (
              <tr key={t.task}>
                <td>{taskLabel(t.task)}</td>
                <td className="num">{t.calls}</td>
                <td className="num">{pct(t.ok_rate)}%</td>
                <td className="num">
                  {t.p50_latency_ms}/{t.p95_latency_ms}
                </td>
                <td className="num">
                  {t.tokens_in}/{t.tokens_out}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {errorEntries.length > 0 && (
        <div style={{ marginTop: 12, fontSize: 12.5, color: 'var(--danger)' }}>
          Ошибки:{' '}
          {errorEntries.map(([k, n], i) => (
            <span key={k}>
              {i > 0 && ' · '}
              {k}: {n}
            </span>
          ))}
        </div>
      )}
    </>
  );
}

// ─── Run breakdown (expanded row) ────────────────────────────────────────────

interface RunVacancy {
  title: string;
  url: string | null;
  company: string | null;
  reason?: string;
  score?: number;
}

function asVacancyList(value: unknown): RunVacancy[] {
  if (!Array.isArray(value)) return [];
  return value.map((v) => {
    const o = (v ?? {}) as Record<string, unknown>;
    return {
      title: typeof o.title === 'string' ? o.title : String(o.title ?? ''),
      url: typeof o.url === 'string' ? o.url : null,
      company: typeof o.company === 'string' ? o.company : null,
      reason: typeof o.reason === 'string' ? o.reason : undefined,
      score: typeof o.score === 'number' ? o.score : undefined,
    };
  });
}

// One vacancy row: a clickable link when we have a URL, so the user can open it
// and verify the AI's decision.
function VacancyRow({ v }: { v: RunVacancy }) {
  return (
    <div style={{ display: 'flex', alignItems: 'baseline', gap: 8, fontSize: 13, lineHeight: 1.5, padding: '3px 0' }}>
      {v.url ? (
        <a href={v.url} target="_blank" rel="noopener noreferrer" style={{ color: 'var(--accent)' }}>
          {v.title}
        </a>
      ) : (
        <span>{v.title}</span>
      )}
      {v.company && <span style={{ color: 'var(--muted)', fontSize: 12 }}>· {v.company}</span>}
      {typeof v.score === 'number' && (
        <span className="mono" style={{ color: 'var(--muted)', fontSize: 11.5 }}>{v.score}</span>
      )}
      {v.reason && (
        <span className="badge badge-faint" style={{ fontSize: 10.5 }}>{skipLabel(v.reason)}</span>
      )}
    </div>
  );
}

function VacancyGroup({ title, items, empty }: { title: string; items: RunVacancy[]; empty: string }) {
  return (
    <div>
      <div className="an-sub" style={{ margin: '0 0 6px' }}>{title} ({items.length})</div>
      {items.length === 0 ? (
        <div style={{ fontSize: 13, color: 'var(--muted)' }}>{empty}</div>
      ) : (
        <div style={{ maxHeight: 220, overflowY: 'auto' }}>
          {items.map((v, i) => <VacancyRow key={`${v.title}-${i}`} v={v} />)}
        </div>
      )}
    </div>
  );
}

function RunBreakdown({ run }: { run: AgentRun }) {
  const skipReasons = asNumberRecord(run.breakdown.skip_reasons);
  const checked = asNumber(run.breakdown.checked);
  const updated = asNumber(run.breakdown.updated);

  const passed = asVacancyList(run.breakdown.passed);
  const sent = asVacancyList(run.breakdown.sent);
  const skipped = asVacancyList(run.breakdown.skipped);
  // Backward-compat: older runs stored only kept_titles (no links).
  const keptTitles = asStringArray(run.breakdown.kept_titles);
  const passedFallback: RunVacancy[] =
    passed.length > 0 ? passed : keptTitles.map((t) => ({ title: t, url: null, company: null }));

  const skipEntries = Object.entries(skipReasons)
    .filter(([, n]) => n > 0)
    .sort((a, b) => b[1] - a[1]);

  const isSync = run.kind === 'status_sync';

  return (
    <div style={{ padding: '4px 4px 8px', display: 'flex', flexDirection: 'column', gap: 14 }}>
      {run.error && (
        <div style={{ fontSize: 12.5, color: 'var(--danger)' }}>Ошибка: {run.error}</div>
      )}

      {isSync ? (
        <div style={{ fontSize: 13, color: 'var(--muted)' }}>
          Проверено: <b style={{ color: 'var(--ink)' }}>{checked ?? 0}</b> · Обновлено:{' '}
          <b style={{ color: 'var(--ink)' }}>{updated ?? 0}</b>
        </div>
      ) : (
        <>
          {skipEntries.length > 0 && (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
              {skipEntries.map(([code, n]) => (
                <span key={code} className="badge badge-faint">{skipLabel(code)}: {n}</span>
              ))}
            </div>
          )}
          <VacancyGroup title="Прошли отбор ИИ" items={passedFallback} empty="Ничего не отобрано" />
          {sent.length > 0 && <VacancyGroup title="Отправлено" items={sent} empty="—" />}
          {skipped.length > 0 ? (
            <VacancyGroup title="Пропущено / отклонено ИИ" items={skipped} empty="Нет пропусков" />
          ) : skipEntries.length > 0 ? (
            <div style={{ fontSize: 12.5, color: 'var(--muted)' }}>
              Пропуски есть (см. причины выше), но детали по вакансиям для старых запусков не сохранялись.
            </div>
          ) : null}
        </>
      )}
    </div>
  );
}

// ─── Runs table ──────────────────────────────────────────────────────────────

function RunsTable({ runs }: { runs: AgentRun[] }) {
  const [expanded, setExpanded] = useState<string | null>(null);

  if (runs.length === 0) {
    return (
      <div style={{ padding: '32px 0', color: 'var(--muted)', fontSize: 13, textAlign: 'center' }}>
        Пока нет запусков — запусти авто-отклики
      </div>
    );
  }

  return (
    <div style={{ overflowX: 'auto', maxHeight: 560, overflowY: 'auto' }}>
      <table className="an-runs">
        <thead>
          <tr>
            <th>Время</th>
            <th>Тип</th>
            <th>Статус</th>
            <th className="num">Найдено</th>
            <th className="num">Отправлено</th>
            <th className="num">Пропущено</th>
            <th className="num">Длит.</th>
          </tr>
        </thead>
        <tbody>
          {runs.map((run) => {
            const pill = statusPill(run.status);
            const open = expanded === run.id;
            return (
              <Fragment key={run.id}>
                <tr
                  className="an-rrow"
                  onClick={() => setExpanded(open ? null : run.id)}
                >
                  <td className="mono">{formatTs(run.started_at)}</td>
                  <td>{KIND_LABELS[run.kind] ?? run.kind}</td>
                  <td>
                    <span className={`badge ${pill.cls}`}>{pill.label}</span>
                  </td>
                  <td className="num">{run.searched}</td>
                  <td className="num">{run.sent}</td>
                  <td className="num">{run.skipped}</td>
                  <td className="num">{(run.duration_ms / 1000).toFixed(1)} с</td>
                </tr>
                {open && (
                  <tr className="an-rexp">
                    <td colSpan={7}>
                      <RunBreakdown run={run} />
                    </td>
                  </tr>
                )}
              </Fragment>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function LiveFeed({
  events,
  connected,
  isLoading,
}: {
  events: LiveEvent[];
  connected: boolean;
  isLoading: boolean;
}) {
  const visible = [...events].reverse().slice(0, 28);

  return (
    <Card style={{ marginBottom: 18 }}>
      <div style={{ padding: '22px 24px' }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12 }}>
          <div>
            <h2
              style={{
                fontFamily: "'Bricolage Grotesque', Geist, sans-serif",
                fontWeight: 600,
                fontSize: 17,
                margin: 0,
              }}
            >
              Сейчас делает агент
            </h2>
            <div className="an-sub">короткий live-log этапов поиска, AI-анализа и отправки</div>
          </div>
          <span className={`badge ${connected ? 'badge-green' : 'badge-faint'}`}>
            {connected ? 'live' : 'offline'}
          </span>
        </div>

        {isLoading ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 12 }}>
            {[0, 1, 2].map((i) => <Skeleton key={i} height={30} width="100%" />)}
          </div>
        ) : visible.length === 0 ? (
          <div style={{ padding: '24px 0', color: 'var(--muted)', fontSize: 13, textAlign: 'center' }}>
            Пока нет live-событий. Запусти авто-отклики или дождись следующего авто-скана.
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 12, maxHeight: 340, overflowY: 'auto' }}>
            {visible.map((event) => {
              const colors = liveLevelStyle(event.level);
              return (
                <div
                  key={event.id}
                  style={{
                    display: 'grid',
                    gridTemplateColumns: '74px 112px 1fr',
                    gap: 12,
                    alignItems: 'baseline',
                    padding: '10px 0',
                    borderBottom: '1px solid var(--border)',
                  }}
                >
                  <span className="mono" style={{ color: 'var(--muted)', fontSize: 12 }}>
                    {formatTime(event.ts)}
                  </span>
                  <span className="mono" style={{ color: 'var(--muted)', fontSize: 12, display: 'inline-flex', alignItems: 'center', gap: 7 }}>
                    <i style={{ width: 7, height: 7, borderRadius: 99, background: colors.dot, display: 'inline-block' }} />
                    {LIVE_STAGE_LABELS[event.stage] ?? event.stage}
                  </span>
                  <span style={{ color: colors.text, fontSize: 13.5, lineHeight: 1.45 }}>
                    <b style={{ color: 'var(--muted)', fontWeight: 500 }}>
                      {LIVE_KIND_LABELS[event.kind] ?? event.kind}:
                    </b>{' '}
                    {event.message}
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </Card>
  );
}

// ─── Sub-module tabs ─────────────────────────────────────────────────────────

type MonTabKey = 'overview' | 'live' | 'tokens' | 'runs';

const MON_TABS: { key: MonTabKey; label: string }[] = [
  { key: 'overview', label: 'Обзор' },
  { key: 'live', label: 'Live-поток' },
  { key: 'tokens', label: 'Токены' },
  { key: 'runs', label: 'Журнал' },
];

// ─── Token spend (AI cost) ───────────────────────────────────────────────────

function compact(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}k`;
  return String(n);
}

// Real tokens where the provider reports them; otherwise estimate from chars
// (~4 chars/token) so a provider that returns 0 tokens (Timeweb) isn't shown as
// "0 spend".
function dayTokens(d: AiDayPoint): { tokens: number; estimated: boolean } {
  const real = d.tokens_in + d.tokens_out;
  if (real > 0) return { tokens: real, estimated: false };
  return { tokens: Math.round((d.input_chars + d.output_chars) / 4), estimated: true };
}

function TokenSpend() {
  const { data: ai, isLoading } = useMonitoringAi();
  const byDay = ai?.by_day ?? [];
  const perDay = byDay.map((d) => ({ date: d.date, ...dayTokens(d) }));
  const total7d = perDay.reduce((s, d) => s + d.tokens, 0);
  const today = perDay.length ? perDay[perDay.length - 1].tokens : 0;
  const estimated = perDay.some((d) => d.estimated);
  const maxDay = Math.max(...perDay.map((d) => d.tokens), 1);
  const tasks = (ai?.by_task ?? []).filter((t) => t.calls > 0);

  return (
    <Card>
      <div style={{ padding: '22px 24px' }}>
        <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', gap: 12 }}>
          <div>
            <h2 style={{ fontFamily: "'Bricolage Grotesque', Geist, sans-serif", fontWeight: 600, fontSize: 17, margin: 0 }}>
              Расход токенов
            </h2>
            <div className="an-sub">потребление ИИ за 7 дней{estimated ? ' · оценка по символам' : ''}</div>
          </div>
          <div style={{ textAlign: 'right' }}>
            <div className="mono" style={{ fontSize: 26, fontWeight: 600 }}>~{compact(total7d)}</div>
            <div className="an-sub" style={{ margin: 0 }}>сегодня ~{compact(today)}</div>
          </div>
        </div>

        {isLoading ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8, marginTop: 12 }}>
            {[0, 1, 2].map((i) => <Skeleton key={i} height={22} width="100%" />)}
          </div>
        ) : perDay.length === 0 ? (
          <div style={{ padding: '20px 0', color: 'var(--muted)', fontSize: 13, textAlign: 'center' }}>
            Пока нет ИИ-вызовов.
          </div>
        ) : (
          <>
            <div style={{ display: 'flex', alignItems: 'flex-end', gap: 6, height: 90, marginTop: 16 }}>
              {perDay.map((d) => (
                <div key={d.date} title={`${d.date}: ~${compact(d.tokens)} токенов`} style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4 }}>
                  <div style={{ width: '100%', height: `${Math.max((d.tokens / maxDay) * 70, 2)}px`, background: 'var(--accent)', borderRadius: 3, opacity: 0.85 }} />
                  <span className="mono" style={{ fontSize: 9.5, color: 'var(--faint)' }}>{d.date.slice(5)}</span>
                </div>
              ))}
            </div>

            {tasks.length > 0 && (
              <div style={{ marginTop: 16, display: 'flex', flexDirection: 'column', gap: 6 }}>
                {tasks.map((t) => {
                  const tok = t.tokens_in + t.tokens_out;
                  return (
                    <div key={t.task} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13, borderBottom: '1px solid var(--border)', padding: '4px 0' }}>
                      <span>{TASK_LABELS[t.task] ?? t.task}</span>
                      <span className="mono" style={{ color: 'var(--muted)' }}>
                        {t.calls} выз. · {tok > 0 ? `${compact(tok)} ток.` : '~симв.'}
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </>
        )}
      </div>
    </Card>
  );
}

// ─── Root export ─────────────────────────────────────────────────────────────

export function MonitoringPage() {
  const [kind, setKind] = useState<string | undefined>(undefined);
  const [tab, setTab] = useState<MonTabKey>('overview');

  const { data: overview, isLoading: loadingOverview } = useMonitoringOverview();
  const { data: runsData, isLoading: loadingRuns } = useMonitoringRuns(kind);
  // Independent of the journal filter: always find the most recent autopilot run
  // so its passed/sent/skipped vacancies are shown up top without hunting.
  const { data: allRunsData } = useMonitoringRuns(undefined);
  const latestAutopilot = allRunsData?.runs.find(
    (r) => r.kind === 'autopilot_scan' || r.kind === 'autopilot_manual',
  );
  const live = useMonitoringLive(60);

  const clicker = overview?.clicker;
  const screening = overview?.screening;
  const ai = overview?.ai;
  const session = overview?.session;

  const sessionPill = SESSION_PILL[session?.status ?? 'unknown'];

  return (
    <>
      <PageHeader crumb="Система" title="Мониторинг" sub="работа авто-кликера и ИИ-агента" />

      <div className="mon-tabs">
        {MON_TABS.map((t) => (
          <button
            key={t.key}
            className={`mon-tab${tab === t.key ? ' act' : ''}`}
            onClick={() => setTab(t.key)}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'live' && (
        <LiveFeed events={live.events} connected={live.connected} isLoading={live.isLoading} />
      )}

      {tab === 'overview' && (
      <>
      {/* Section A - health tiles */}
      {loadingOverview || !overview ? (
        <TilesSkeleton />
      ) : (
        <div className="an-kpis">
          <HealthTile
            label="Авто-кликер"
            value={clicker?.sent_today ?? 0}
            sub={`За 7 дней: ${clicker?.sent_7d ?? 0} · Успешность ${pct(clicker?.success_rate ?? 0)}%`}
            footer={
              clicker?.last_run_at
                ? `Последний запуск ${formatTs(clicker.last_run_at)}${
                    clicker.last_run_status ? ` · ${clicker.last_run_status}` : ''
                  }`
                : 'Запусков ещё не было'
            }
            delay={0}
          />
          <HealthTile
            label="ИИ-скрининг"
            value={`${pct(screening?.keep_rate ?? 0)}%`}
            sub={`Оставлено ${screening?.kept ?? 0} · Отклонено ${screening?.rejected ?? 0}`}
            footer="Проходят отбор"
            delay={50}
          />
          <HealthTile
            label="ИИ-агент"
            value={ai?.calls_today ?? 0}
            sub={`Успешность ${pct(ai?.ok_rate ?? 0)}% · p95 ${ai?.p95_latency_ms ?? 0} мс`}
            footer="Вызовов сегодня"
            delay={100}
          />
          <HealthTile
            label="Сессия hh.ru"
            value={<span className={`badge ${sessionPill.cls}`}>{sessionPill.label}</span>}
            footer={
              session?.status === 'expired'
                ? `Последняя ошибка ${formatTs(session?.last_failed_at ?? null)}`
                : `Последний успех ${formatTs(session?.last_ok_at ?? null)}`
            }
            delay={150}
          />
        </div>
      )}

      {/* Latest autopilot run - passed / sent / skipped vacancies WITH links,
          shown up top so the rejected/skipped ones are visible without hunting. */}
      {latestAutopilot && (
        <div style={{ marginBottom: 18 }}>
          <Card>
            <div style={{ padding: '22px 24px' }}>
              <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', gap: 12 }}>
                <div>
                  <h2 style={{ fontFamily: "'Bricolage Grotesque', Geist, sans-serif", fontWeight: 600, fontSize: 17, margin: 0 }}>
                    Последний прогон автопилота
                  </h2>
                  <div className="an-sub">что ИИ отобрал, отправил и отклонил — со ссылками на вакансии</div>
                </div>
                <span className="mono" style={{ color: 'var(--muted)', fontSize: 12, whiteSpace: 'nowrap' }}>
                  {formatTs(latestAutopilot.started_at)}
                </span>
              </div>
              <div style={{ marginTop: 12 }}>
                <RunBreakdown run={latestAutopilot} />
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Section B - skip reasons + AI by task */}
      <div className="an-grid" style={{ marginBottom: 18 }}>
        <Card>
          <div style={{ padding: '22px 24px' }}>
            <h2
              style={{
                fontFamily: "'Bricolage Grotesque', Geist, sans-serif",
                fontWeight: 600,
                fontSize: 17,
                margin: 0,
              }}
            >
              Причины пропусков
            </h2>
            <div className="an-sub">почему кликер не отправил</div>
            {loadingOverview || !overview ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 8 }}>
                {[0, 1, 2].map((i) => (
                  <Skeleton key={i} height={24} width={`${100 - i * 18}%`} />
                ))}
              </div>
            ) : (
              <SkipReasons reasons={clicker?.top_skip_reasons ?? {}} />
            )}
          </div>
        </Card>

        <Card>
          <div style={{ padding: '22px 24px' }}>
            <h2
              style={{
                fontFamily: "'Bricolage Grotesque', Geist, sans-serif",
                fontWeight: 600,
                fontSize: 17,
                margin: 0,
              }}
            >
              ИИ-агент по задачам
            </h2>
            <div className="an-sub">вызовы, латентность, токены</div>
            {loadingOverview || !overview ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 8 }}>
                {[0, 1, 2].map((i) => (
                  <Skeleton key={i} height={28} width="100%" />
                ))}
              </div>
            ) : (
              <AiByTask tasks={ai?.by_task ?? []} topErrors={ai?.top_errors ?? {}} />
            )}
          </div>
        </Card>
      </div>
      </>
      )}

      {tab === 'tokens' && <TokenSpend />}

      {tab === 'runs' && (
      <Card>
        <div style={{ padding: '22px 24px' }}>
          <h2
            style={{
              fontFamily: "'Bricolage Grotesque', Geist, sans-serif",
              fontWeight: 600,
              fontSize: 17,
              margin: 0,
            }}
          >
            Журнал запусков
          </h2>
          <div className="an-sub">история работы агентов — клик по строке раскрывает детали</div>

          <div className="an-chiprow">
            {RUN_FILTERS.map((f) => (
              <button
                key={f.label}
                className={`an-chip${kind === f.kind ? ' act' : ''}`}
                onClick={() => setKind(f.kind)}
              >
                {f.label}
              </button>
            ))}
          </div>

          {loadingRuns ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 8 }}>
              {[0, 1, 2, 3, 4].map((i) => (
                <Skeleton key={i} height={36} width="100%" />
              ))}
            </div>
          ) : (
            <RunsTable runs={runsData?.runs ?? []} />
          )}
        </div>
      </Card>
      )}
    </>
  );
}
