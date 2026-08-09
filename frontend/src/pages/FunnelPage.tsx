import { useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/PageHeader';
import { Card, Skeleton } from '@/components/ui';
import { useFunnel, useApplicationsList } from '@/lib/hooks/useFunnel';
import { useTransitionApplication, useSyncStatuses } from '@/lib/hooks/useApplication';
import type { ApplicationStage, Application } from '@/lib/api/applications';

// FunnelPage - wired to real backend per API_CONTRACT.md.
// Kanban columns: GET /applications (grouped by stage field)
// Funnel counts: GET /applications/funnel (counts per stage)
// Transitions: POST /applications/{id}/transition

// vacancy_ref is freeform: a URL, or our "source:id:title" form. Derive a human
// title + a short source label from whichever shape it is.
function parseVacancy(ref: string): { title: string; source: string } {
  if (/^https?:\/\//i.test(ref)) {
    try {
      const u = new URL(ref);
      return { title: decodeURIComponent(u.pathname.slice(1)) || u.hostname, source: u.hostname.replace('www.', '') };
    } catch {
      // fall through to the colon form
    }
  }
  const parts = ref.split(':');
  if (parts.length >= 3) return { title: parts.slice(2).join(':').trim(), source: parts[0] };
  return { title: ref.length > 48 ? ref.slice(0, 48) + '...' : ref, source: '' };
}

// Prefer the real vacancy title the backend stores; fall back to whatever we can
// derive from vacancy_ref (so old rows without a title still show something).
function vacancyLabel(item: Application): string {
  return item.vacancy_title?.trim() || parseVacancy(item.vacancy_ref).title;
}

// ─── Source (platform) tagging ────────────────────────────────────────────────

// Colour + label per job source, so funnel cards are visually tagged by platform.
const SOURCE_META: Record<string, { label: string; color: string }> = {
  hh_web: { label: 'hh.ru', color: '#d6001c' },
  superjob: { label: 'SuperJob', color: '#16b364' },
  habr: { label: 'Habr', color: '#65a3ff' },
  remoteok: { label: 'RemoteOK', color: '#f59e0b' },
  linkedin: { label: 'LinkedIn', color: '#0a66c2' },
};

// The reliable source is ``item.source``; fall back to whatever we can derive
// from the freeform vacancy_ref for older rows saved before source was stored.
function resolveSourceKey(item: Application): string {
  const raw = (item.source || parseVacancy(item.vacancy_ref).source || '').toLowerCase();
  if (raw.includes('hh')) return 'hh_web';
  if (raw.includes('superjob')) return 'superjob';
  if (raw.includes('habr')) return 'habr';
  if (raw.includes('remote')) return 'remoteok';
  if (raw.includes('linkedin')) return 'linkedin';
  return raw || 'other';
}

function sourceMeta(key: string): { label: string; color: string } {
  return SOURCE_META[key] ?? { label: key === 'other' ? 'другое' : key, color: '#7c8291' };
}

function SourceTag({ sourceKey }: { sourceKey: string }) {
  const { label, color } = sourceMeta(sourceKey);
  return (
    <span
      className="src-tag"
      style={{ color, background: `color-mix(in srgb, ${color} 16%, transparent)` }}
    >
      <span className="dot" style={{ background: color }} />
      {label}
    </span>
  );
}

// ─── Column config ────────────────────────────────────────────────────────────

interface ColConfig {
  status: ApplicationStage;
  label: string;
  dotColor: string;
}

const COL_CONFIGS: ColConfig[] = [
  { status: 'draft', label: 'Черновик', dotColor: '#7c8499' },
  { status: 'sent', label: 'Отправлено', dotColor: 'var(--accent)' },
  { status: 'viewed', label: 'Просмотрено', dotColor: '#7c8499' },
  { status: 'replied', label: 'Ответ', dotColor: 'var(--accent2)' },
  { status: 'invited', label: 'Приглашение', dotColor: 'var(--ok)' },
  { status: 'rejected', label: 'Отказ', dotColor: 'var(--danger)' },
];

// ─── Kanban card ──────────────────────────────────────────────────────────────

function KanbanCard({ item }: { item: Application }) {
  const isLead = item.stage === 'replied' || item.stage === 'invited';
  const hasInterview = item.stage === 'invited';

  const label = vacancyLabel(item);
  const sourceKey = resolveSourceKey(item);
  const initial = label.charAt(0).toUpperCase();

  return (
    <Link className="kcard" to={`/application/${item.id}`}>
      <div className="kt">
        <span className="klogo" style={{ background: sourceMeta(sourceKey).color }}>
          {initial}
        </span>
        <div>
          <div className="ktitle">{label}</div>
          <div className="kco">{item.external_ref ?? ''}</div>
        </div>
      </div>
      <div className="kfoot">
        <SourceTag sourceKey={sourceKey} />
        {isLead && !hasInterview && (
          <span className="badge badge-blue" style={{ fontSize: 10, padding: '2px 6px' }}>лид</span>
        )}
        {hasInterview && (
          <span className="badge badge-green" style={{ fontSize: 10, padding: '2px 6px' }}>
            <span className="dot" />
            интервью
          </span>
        )}
      </div>
    </Link>
  );
}

// ─── Empty column ─────────────────────────────────────────────────────────────

function IconX() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
      <path d="M18 6 6 18M6 6l12 12" />
    </svg>
  );
}

function ColEmpty() {
  return (
    <div className="kcol-empty">
      <IconX />
      Пусто
    </div>
  );
}

// ─── Kanban column ────────────────────────────────────────────────────────────

function KanbanColumn({
  config,
  count,
  items,
}: {
  config: ColConfig;
  count: number;
  items: Application[];
}) {
  return (
    <div className="kcol">
      <div className="kcol-head">
        <span className="dot" style={{ background: config.dotColor }} />
        <span className="nm">{config.label}</span>
        <span className="ct">{count}</span>
      </div>
      <div className="kcol-body">
        {items.length === 0 ? (
          <ColEmpty />
        ) : (
          items.map((item) => <KanbanCard key={item.id} item={item} />)
        )}
      </div>
    </div>
  );
}

// ─── Conversion strip (real funnel counts) ────────────────────────────────────

interface ConvItem {
  label: string;
  value: number;
  pct: number | null;
}

interface ConvStripProps {
  sent: number;
  viewed: number;
  replied: number;
  invited: number;
}

function ConvStrip({ sent, viewed, replied, invited }: ConvStripProps) {
  const items: ConvItem[] = [
    { label: 'Отправлено', value: sent, pct: null },
    { label: 'Просмотрено', value: viewed, pct: sent > 0 ? Math.round((viewed / sent) * 100) : null },
    { label: 'Ответ', value: replied, pct: sent > 0 ? Math.round((replied / sent) * 100) : null },
    { label: 'Приглашение', value: invited, pct: replied > 0 ? Math.round((invited / replied) * 100) : null },
  ];

  return (
    <div className="conv-strip">
      {items.map((item, i) => (
        <Card key={item.label} className="conv">
          {i > 0 && <div className="ar">-&gt;</div>}
          <div>
            <div className="cv">{item.value}</div>
            <div className="cl">{item.label}</div>
          </div>
          {item.pct !== null && <span className="pct">{item.pct}%</span>}
        </Card>
      ))}
    </div>
  );
}

// ─── List view status badge ───────────────────────────────────────────────────

function StatusBadge({ status }: { status: ApplicationStage }) {
  const map: Record<ApplicationStage, [string, string]> = {
    draft: ['badge-faint', 'Черновик'],
    sent: ['badge-blue', 'Отправлено'],
    viewed: ['badge-faint', 'Просмотрено'],
    replied: ['badge-blue', 'Ответ'],
    invited: ['badge-green', 'Приглашение'],
    rejected: ['badge-red', 'Отказ'],
    failed: ['badge-red', 'Ошибка'],
  };
  const [cls, label] = map[status] ?? ['badge-faint', status];
  return <span className={`badge ${cls}`}>{label}</span>;
}

// ─── Transition button ────────────────────────────────────────────────────────

const STAGE_LABELS_RU: Record<ApplicationStage, string> = {
  draft: 'Черновик',
  sent: 'Отправлено',
  viewed: 'Просмотрено',
  replied: 'Ответ',
  invited: 'Приглашение',
  rejected: 'Отказ',
  failed: 'Ошибка',
};

function TransitionButton({ appId, currentStage }: { appId: string; currentStage: ApplicationStage }) {
  const transition = useTransitionApplication();
  const NEXT: Partial<Record<ApplicationStage, ApplicationStage>> = {
    draft: 'sent',
    sent: 'viewed',
    viewed: 'replied',
    replied: 'invited',
  };
  const next = NEXT[currentStage];
  if (!next) return null;
  return (
    <button
      className="btn btn-ghost btn-sm"
      style={{ fontSize: 11 }}
      disabled={transition.isPending}
      onClick={(e) => {
        e.preventDefault();
        transition.mutate({ id: appId, target: next });
      }}
    >
      Отметить: {STAGE_LABELS_RU[next]}
    </button>
  );
}

// ─── Loading skeleton ─────────────────────────────────────────────────────────

function FunnelSkeleton() {
  return (
    <>
      <div className="conv-strip">
        {[0, 1, 2, 3].map((i) => <Card key={i} className="conv"><Skeleton height={48} /></Card>)}
      </div>
      <div className="kanban">
        {[0, 1, 2, 3, 4].map((i) => (
          <div key={i} className="kcol">
            <div className="kcol-head"><Skeleton height={20} /></div>
            <div className="kcol-body"><Skeleton height={80} /><Skeleton height={80} /></div>
          </div>
        ))}
      </div>
    </>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

// ─── Status sync control (reconcile stages from hh.ru) ────────────────────────

function SyncStatuses() {
  const sync = useSyncStatuses();
  const [msg, setMsg] = useState<string | null>(null);
  const didAuto = useRef(false);

  async function run(auto: boolean) {
    try {
      const res = await sync.mutateAsync();
      if (!res) return;
      if (!res.connected) {
        // On an automatic mount-sync, stay quiet when there's no session.
        if (!auto) setMsg('Подключите сессию hh.ru, чтобы обновлять статусы откликов.');
        return;
      }
      if (res.updated > 0) setMsg(`Обновлено статусов: ${res.updated}`);
      else if (!auto) setMsg('Новых изменений нет.');
    } catch {
      if (!auto) setMsg('Не удалось обновить статусы. Попробуйте ещё раз.');
    }
  }

  // Auto-sync once on mount so the funnel reflects the latest employer actions.
  useEffect(() => {
    if (didAuto.current) return;
    didAuto.current = true;
    void run(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!msg) return;
    const t = setTimeout(() => setMsg(null), 4000);
    return () => clearTimeout(t);
  }, [msg]);

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
      {msg && <span style={{ fontSize: 12.5, color: 'var(--muted)' }}>{msg}</span>}
      <button
        className="btn btn-secondary btn-sm"
        onClick={() => void run(false)}
        disabled={sync.isPending}
        title="Проверить на hh.ru, кто посмотрел, ответил, пригласил или отказал"
      >
        <svg viewBox="0 0 24 24" width={14} height={14} fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" style={{ marginRight: 6 }}>
          <path d="M21 12a9 9 0 1 1-3-6.7L21 8" />
          <path d="M21 3v5h-5" />
        </svg>
        {sync.isPending ? 'Обновляю…' : 'Обновить статусы'}
      </button>
    </div>
  );
}

export function FunnelPage() {
  const { data: funnelEnv, isLoading: loadingFunnel } = useFunnel();
  const { data: listEnv, isLoading: loadingList } = useApplicationsList();
  const [viewMode, setViewMode] = useState<'kanban' | 'list'>('kanban');

  const isLoading = loadingFunnel || loadingList;

  const funnelData = funnelEnv?.data;
  const applications = useMemo<Application[]>(() => listEnv?.data ?? [], [listEnv]);

  // Client-side platform filter: which sources are present, and which are hidden.
  const presentSources = useMemo(() => {
    const set = new Set<string>();
    applications.forEach((a) => set.add(resolveSourceKey(a)));
    return [...set];
  }, [applications]);
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const filtering = hidden.size > 0;
  const visible = filtering
    ? applications.filter((a) => !hidden.has(resolveSourceKey(a)))
    : applications;

  function toggleSource(key: string) {
    setHidden((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  }

  // Group applications by stage for kanban columns
  const byStage: Record<string, Application[]> = {};
  for (const app of visible) {
    if (!byStage[app.stage]) byStage[app.stage] = [];
    byStage[app.stage].push(app);
  }

  const counts = funnelData?.counts;
  const totalSent = counts?.sent ?? 0;
  const totalReplied = counts?.replied ?? 0;

  return (
    <>
      <PageHeader
        crumb="Отклики"
        title="Воронка"
        sub={`${totalSent} отправлено · ${totalReplied} ответов`}
        actions={
          <>
            <SyncStatuses />
            <div className="tabs viewtabs">
              <button
                className={`tab${viewMode === 'kanban' ? ' act' : ''}`}
                onClick={() => setViewMode('kanban')}
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                  <rect x="3" y="4" width="5" height="16" rx="1" />
                  <rect x="10" y="4" width="5" height="16" rx="1" />
                  <rect x="17" y="4" width="4" height="16" rx="1" />
                </svg>
                Канбан
              </button>
              <button
                className={`tab${viewMode === 'list' ? ' act' : ''}`}
                onClick={() => setViewMode('list')}
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
                  <path d="M4 6h16M4 12h16M4 18h16" />
                </svg>
                Список
              </button>
            </div>
          </>
        }
      />

      {isLoading ? (
        <FunnelSkeleton />
      ) : (
        <>
          {/* Conversion metrics - real data from GET /applications/funnel */}
          <ConvStrip
            sent={counts?.sent ?? 0}
            viewed={counts?.viewed ?? 0}
            replied={counts?.replied ?? 0}
            invited={counts?.invited ?? 0}
          />

          {presentSources.length > 1 && (
            <div className="src-filter">
              <span className="src-filter-label">Платформы:</span>
              {presentSources.map((key) => {
                const off = hidden.has(key);
                const { label, color } = sourceMeta(key);
                return (
                  <button
                    key={key}
                    type="button"
                    className={`src-chip${off ? ' off' : ''}`}
                    style={off ? undefined : { color, borderColor: color, background: `color-mix(in srgb, ${color} 12%, transparent)` }}
                    onClick={() => toggleSource(key)}
                  >
                    <span className="dot" style={{ background: off ? 'var(--faint)' : color }} />
                    {label}
                  </button>
                );
              })}
            </div>
          )}

          {viewMode === 'kanban' ? (
            <div className="kanban">
              {COL_CONFIGS.map((cfg) => {
                const items = byStage[cfg.status] ?? [];
                const count = filtering ? items.length : (counts?.[cfg.status] ?? items.length);
                return (
                  <KanbanColumn
                    key={cfg.status}
                    config={cfg}
                    count={count}
                    items={items}
                  />
                );
              })}
            </div>
          ) : (
            // List view
            visible.length === 0 ? (
              <Card>
                <div style={{ padding: 32, textAlign: 'center', color: 'var(--muted)', fontSize: 14 }}>
                  Откликов пока нет. Начните откликаться — они появятся здесь.
                </div>
              </Card>
            ) : (
              <Card>
                <div className="table-wrap">
                  <table className="table">
                    <thead>
                      <tr>
                        <th>Вакансия</th>
                        <th>Этап</th>
                        <th>Ссылка</th>
                        <th>Действия</th>
                      </tr>
                    </thead>
                    <tbody>
                      {visible.map((item) => {
                        const label = vacancyLabel(item);
                        return (
                          <tr key={item.id}>
                            <td>
                              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                                <SourceTag sourceKey={resolveSourceKey(item)} />
                                <Link to={`/application/${item.id}`} style={{ fontWeight: 500 }}>{label}</Link>
                              </div>
                            </td>
                            <td><StatusBadge status={item.stage} /></td>
                            <td style={{ fontFamily: 'Geist Mono', fontSize: 12, color: 'var(--faint)' }}>
                              {item.external_ref ?? '-'}
                            </td>
                            <td>
                              <TransitionButton appId={item.id} currentStage={item.stage} />
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </Card>
            )
          )}
        </>
      )}
    </>
  );
}
