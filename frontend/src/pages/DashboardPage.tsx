import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Card, CardHead, Kpi, Progress, Skeleton } from '@/components/ui';
import { useDashboardOverview, useDashboardFunnel } from '@/lib/hooks/useDashboard';
import { useNotifications } from '@/lib/hooks/useNotifications';
import type { Notification, NotificationType } from '@/lib/api/notifications';
import type { ApplicationFunnelCounts } from '@/lib/api/applications';

// DashboardPage - every panel is backed by a real endpoint:
//   KPI cards + donut : GET /analytics/overview + GET /applications/funnel
//   Stage breakdown   : GET /applications/funnel
//   Activity feed     : GET /notifications
//   Export            : client-side CSV of the live stats above
// There is no autopilot / timeseries / by-platform endpoint, so those panels
// were dropped rather than faked.

// ─── Helpers ──────────────────────────────────────────────────────────────────

function timeAgo(iso: string): string {
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return '';
  const s = Math.max(0, Math.floor((Date.now() - then) / 1000));
  if (s < 60) return 'только что';
  const m = Math.floor(s / 60);
  if (m < 60) return `${m} мин назад`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h} ч назад`;
  const d = Math.floor(h / 24);
  if (d < 7) return `${d} дн назад`;
  return new Date(iso).toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' });
}

function downloadCsv(filename: string, rows: (string | number)[][]) {
  const body = rows.map((r) => r.map((c) => `"${String(c).replace(/"/g, '""')}"`).join(',')).join('\n');
  const blob = new Blob(['﻿' + body], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

// ─── Icons ────────────────────────────────────────────────────────────────────

const svg = (d: string, w = 24) => (
  <svg viewBox="0 0 24 24" width={w} height={w} fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d={d} /></svg>
);
const ICON = {
  bolt: svg('M13 3L4 14h7l-1 7 10-12h-7l0-6Z'),
  reply: svg('M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2Z'),
  star: svg('M12 3l2.5 5 5.5.8-4 3.9 1 5.5L12 16l-5 2.7 1-5.5-4-3.9 5.5-.8Z'),
  clock: svg('M21 12a9 9 0 1 1-9-9M12 7v5l3 2'),
  export: svg('M12 3v12M8 11l4 4 4-4M4 19h16'),
  bell: svg('M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 0 1-3.4 0'),
  check: svg('M5 12l5 5L20 7'),
  alert: svg('M12 9v4M12 17h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z'),
};

// ─── Autopilot entry card (honest: no auto-apply engine endpoint yet) ─────────

function AutopilotCard() {
  return (
    <Card className="autopilot">
      <span className="ap-ic">{ICON.bolt}</span>
      <div style={{ flex: 1 }}>
        <div className="ap-t">Авто-отклики</div>
        <div className="ap-d">Настройте фильтры и резюме, чтобы откликаться автоматически</div>
      </div>
      <Link to="/autopilot" className="btn btn-secondary btn-sm">Настроить</Link>
    </Card>
  );
}

// ─── KPI skeleton ─────────────────────────────────────────────────────────────

function KpiSkeleton() {
  return (
    <div className="kpis">
      {[0, 1, 2, 3].map((i) => (
        <Card key={i} className="kpi">
          <Skeleton height={12} width="60%" />
          <div style={{ marginTop: 12 }}><Skeleton height={34} width="40%" /></div>
          <div style={{ marginTop: 8 }}><Skeleton height={11} width="70%" /></div>
        </Card>
      ))}
    </div>
  );
}

// ─── Status donut (real funnel counts) ────────────────────────────────────────

function StatusDonut({ total, replied, invited }: { total: number; replied: number; invited: number }) {
  const noReply = Math.max(0, total - replied - invited);
  const R = 54;
  const C = 2 * Math.PI * R;
  const segments = total === 0 ? [] : [
    { value: noReply, color: 'var(--accent)' },
    { value: replied, color: 'var(--ok)' },
    { value: invited, color: 'var(--accent2)' },
  ];
  let offset = 0;
  return (
    <Card>
      <CardHead title="Статусы откликов" />
      <div className="donut-wrap">
        <svg width="132" height="132" viewBox="0 0 132 132">
          <circle cx="66" cy="66" r={R} fill="none" stroke="var(--surface2)" strokeWidth="16" />
          {total > 0 && (
            <g transform="rotate(-90 66 66)" fill="none" strokeWidth="16" strokeLinecap="butt">
              {segments.map((seg, i) => {
                const len = C * (seg.value / total);
                const el = <circle key={i} cx="66" cy="66" r={R} fill="none" stroke={seg.color} strokeDasharray={`${len} ${C - len}`} strokeDashoffset={-offset} />;
                offset += len;
                return el;
              })}
            </g>
          )}
          <text x="66" y="62" textAnchor="middle" fontFamily="Geist" fontSize="26" fontWeight="600" fill="var(--ink)">{total}</text>
          <text x="66" y="80" textAnchor="middle" fontFamily="Geist Mono" fontSize="10" fill="var(--muted)">всего</text>
        </svg>
        <div className="dleg">
          <div className="r"><span className="sw" style={{ background: 'var(--accent)' }} /><span className="nm">Без ответа</span><span className="vv">{noReply}</span></div>
          <div className="r"><span className="sw" style={{ background: 'var(--ok)' }} /><span className="nm">Ответили</span><span className="vv">{replied}</span></div>
          <div className="r"><span className="sw" style={{ background: 'var(--accent2)' }} /><span className="nm">Приглашения</span><span className="vv">{invited}</span></div>
        </div>
      </div>
    </Card>
  );
}

// ─── Stage breakdown (real funnel counts, replaces the faked platform card) ───

const STAGES: { key: keyof ApplicationFunnelCounts; label: string }[] = [
  { key: 'sent', label: 'Отправлено' },
  { key: 'viewed', label: 'Просмотрено' },
  { key: 'replied', label: 'Ответы' },
  { key: 'invited', label: 'Приглашения' },
  { key: 'rejected', label: 'Отказы' },
];

function StageCard({ counts }: { counts: ApplicationFunnelCounts | undefined }) {
  const rows = STAGES.map((s) => ({ ...s, count: counts?.[s.key] ?? 0 }));
  const max = Math.max(1, ...rows.map((r) => r.count));
  const any = rows.some((r) => r.count > 0);
  return (
    <Card>
      <CardHead title="Этапы откликов" actions={<Badge tone="faint">по статусу</Badge>} />
      <div className="card-body" style={{ paddingTop: 8 }}>
        {!any ? (
          <div style={{ color: 'var(--muted)', fontSize: 13.5, padding: '12px 0' }}>
            Пока нет откликов. Начните поиск, чтобы увидеть распределение по этапам.
          </div>
        ) : (
          rows.map((r) => (
            <div key={r.key} className="prow">
              <span className="pn">{r.label}</span>
              <Progress value={(r.count / max) * 100} />
              <span className="pv">{r.count}</span>
            </div>
          ))
        )}
      </div>
    </Card>
  );
}

// ─── Activity feed (real notifications) ───────────────────────────────────────

function feedTone(type: NotificationType): { tone: 'ok' | 'ac' | 'wn'; icon: React.ReactNode } {
  switch (type) {
    case 'application.status_changed': return { tone: 'ok', icon: ICON.check };
    case 'system.alert': return { tone: 'wn', icon: ICON.alert };
    case 'ai.task_done': return { tone: 'ac', icon: ICON.bolt };
    default: return { tone: 'ac', icon: ICON.bell };
  }
}

function ActivityCard() {
  const { data: env, isLoading } = useNotifications();
  const items: Notification[] = (env?.data ?? []).slice(0, 6);
  return (
    <Card>
      <CardHead title="Активность" actions={<Link to="/notifications" className="badge badge-blue">все</Link>} />
      <div className="feed">
        {isLoading ? (
          <div style={{ padding: 8 }}><Skeleton height={48} /></div>
        ) : items.length === 0 ? (
          <div style={{ color: 'var(--muted)', fontSize: 13.5, padding: '16px 4px' }}>
            Здесь появятся события: модерация, ответы на отклики, готовые AI-задачи.
          </div>
        ) : (
          items.map((n) => {
            const { tone, icon } = feedTone(n.type);
            return (
              <div key={n.id} className="fitem">
                <span className={`fi ${tone}`}>{icon}</span>
                <div>
                  <div className="ft">{n.title}{n.body ? <> {' '}<span style={{ color: 'var(--muted)' }}>{n.body}</span></> : null}</div>
                  <div className="tm">{timeAgo(n.created_at)}</div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </Card>
  );
}

// ─── Root ─────────────────────────────────────────────────────────────────────

export function DashboardPage() {
  const { data: overviewEnv, isLoading: loadingOverview } = useDashboardOverview();
  const { data: funnelEnv, isLoading: loadingFunnel } = useDashboardFunnel();

  const overview = overviewEnv?.data;
  const funnel = funnelEnv?.data;
  const isLoading = loadingOverview || loadingFunnel;

  function handleExport() {
    const rows: (string | number)[][] = [
      ['Метрика', 'Значение'],
      ['Отправлено откликов', overview?.total_applications ?? 0],
      ['Ответы', overview?.responses ?? 0],
      ['Доля ответов', `${Math.round((overview?.response_rate ?? 0) * 100)}%`],
      ['Активные поиски', overview?.active_searches ?? 0],
      [],
      ['Этап', 'Количество'],
      ...STAGES.map((s) => [s.label, funnel?.counts[s.key] ?? 0] as (string | number)[]),
    ];
    downloadCsv(`jobpilot-report-${new Date().toISOString().slice(0, 10)}.csv`, rows);
  }

  const kpis = overview ? [
    { id: 'sent', label: 'Отправлено откликов', value: overview.total_applications, sub: <>{overview.active_searches} активных поисков</>, icon: ICON.bolt },
    { id: 'replies', label: 'Ответы', value: overview.responses, sub: <><span className="up">{Math.round(overview.response_rate * 100)}%</span> доля ответов</>, icon: ICON.reply },
    { id: 'invited', label: 'Приглашения', value: funnel?.counts.invited ?? 0, sub: <>из {funnel?.counts.replied ?? 0} ответов</>, icon: ICON.star },
    { id: 'active', label: 'Активные поиски', value: overview.active_searches, sub: 'выполняются сейчас', icon: ICON.clock },
  ] : null;

  return (
    <>
      <PageHeader
        crumb="Обзор"
        title="Дешборд"
        sub="Данные в реальном времени"
        actions={
          <>
            <Link to="/notifications" className="tbtn notif-btn" aria-label="Уведомления">
              {ICON.bell}
              <span className="notif-dot" />
            </Link>
            <Button trailingIcon={null} onClick={handleExport} disabled={!overview}>
              {ICON.export}
              Скачать отчёт
            </Button>
          </>
        }
      />

      <AutopilotCard />

      {isLoading ? (
        <KpiSkeleton />
      ) : kpis === null ? (
        <div className="kpis" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 32, color: 'var(--muted)', fontSize: 14 }}>
          Данных пока нет - начните искать и откликаться, и здесь появятся метрики.
        </div>
      ) : (
        <div className="kpis">
          {kpis.map((k) => <Kpi key={k.id} label={k.label} value={k.value} icon={k.icon} sub={k.sub} />)}
        </div>
      )}

      <div className="grid2">
        <StageCard counts={funnel?.counts} />
        <StatusDonut
          total={overview?.total_applications ?? 0}
          replied={funnel?.counts.replied ?? 0}
          invited={funnel?.counts.invited ?? 0}
        />
      </div>

      <ActivityCard />
    </>
  );
}
