import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Card, CardHead, Kpi, Progress, Skeleton, Toggle } from '@/components/ui';
import { useState } from 'react';

// ─── DashboardPage — 1:1 with design/app/dashboard.html ──────────────────────
// All numeric sample data is MOCK-MOCK (TZ §23). Each block names the endpoint
// that will replace it once backend is ready.

// ─── MOCK-MOCK dataset: replace with GET /api/v1/analytics/me/overview ───────
const MOCK_MOCK_kpis = [
  {
    id: 'sent',
    label: 'Отправлено',
    value: 142,
    sub: <><span className="up">+18</span> к прошлой неделе</>,
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M13 3L4 14h7l-1 7 10-12h-7l0-6Z" />
      </svg>
    ),
  },
  {
    id: 'replies',
    label: 'Ответов',
    value: 44,
    sub: <><span className="up">31%</span> отклик-рейт</>,
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2Z" />
      </svg>
    ),
  },
  {
    id: 'interviews',
    label: 'Интервью',
    value: 9,
    sub: <><span className="up">+3</span> на неделе</>,
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 3l2.5 5 5.5.8-4 3.9 1 5.5L12 16l-5 2.7 1-5.5-4-3.9 5.5-.8Z" />
      </svg>
    ),
  },
  {
    id: 'queue',
    label: 'В очереди',
    value: 27,
    sub: 'обработка идёт',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M21 12a9 9 0 1 1-9-9" /><path d="M12 7v5l3 2" />
      </svg>
    ),
  },
] as const;

// ─── MOCK-MOCK dataset: replace with GET /api/v1/analytics/me/by-platform ────
const MOCK_MOCK_platforms = [
  { name: 'hh.ru', rate: 34 },
  { name: 'SuperJob', rate: 28 },
  { name: 'Avito', rate: 19 },
] as const;

// ─── MOCK-MOCK dataset: replace with GET /api/v1/notifications?limit=4 ───────
type FeedTone = 'ok' | 'ac' | 'wn';
const MOCK_MOCK_feed: { tone: FeedTone; text: React.ReactNode; time: string; icon: React.ReactNode }[] = [
  {
    tone: 'ac',
    text: <><b>Яндекс</b> ответил на отклик</>,
    time: '10:14 · засчитан как лид',
    icon: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2Z" /></svg>,
  },
  {
    tone: 'ok',
    text: <><b>VK</b> прислал приглашение</>,
    time: '09:02',
    icon: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12l5 5L20 7" /></svg>,
  },
  {
    tone: 'ac',
    text: <>Скоринг 24 вакансий завершён</>,
    time: '08:30',
    icon: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M13 3L4 14h7l-1 7 10-12h-7l0-6Z" /></svg>,
  },
  {
    tone: 'wn',
    text: <>Ключ TheirStack недействителен</>,
    time: 'вчера, 18:42',
    icon: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 9v4M12 17h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" /></svg>,
  },
];

// ─── MOCK-MOCK: autopilot status — replace with GET /api/v1/applications/auto/status ─
const MOCK_MOCK_autopilot = {
  active: true,
  sentToday: 12,
  dailyLimit: 30,
  nextBatchMin: 18,
};

// ─── KPI skeleton (loading state) ────────────────────────────────────────────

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

// ─── Autopilot status card ────────────────────────────────────────────────────

function AutopilotCard() {
  // MOCK-MOCK: autopilot active state — replace with GET /api/v1/applications/auto/status
  const [active, setActive] = useState(MOCK_MOCK_autopilot.active);

  return (
    <Card className="autopilot">
      <span className="ap-ic">
        <svg viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M13 3L4 14h7l-1 7 10-12h-7l0-6Z" />
        </svg>
      </span>
      <div style={{ flex: 1 }}>
        <div className="ap-t">Автопилот {active ? 'работает' : 'выключен'}</div>
        {/* MOCK-MOCK: sentToday / dailyLimit / nextBatchMin from GET /api/v1/applications/auto/status */}
        <div className="ap-d">
          сегодня отправлено {MOCK_MOCK_autopilot.sentToday} из {MOCK_MOCK_autopilot.dailyLimit} · следующая пачка через {MOCK_MOCK_autopilot.nextBatchMin} мин
        </div>
      </div>
      <Link to="/autopilot" className="btn btn-secondary btn-sm">Настроить</Link>
      {/* MOCK-MOCK: toggle wires to PATCH /api/v1/applications/auto/settings */}
      <Toggle checked={active} onChange={setActive} ariaLabel="Переключить автопилот" />
    </Card>
  );
}

// ─── Applications / replies line chart (SVG matching the design exactly) ──────

function ApplicationsChart() {
  return (
    <Card>
      <CardHead
        title="Отклики и ответы"
        actions={
          <div style={{ display: 'flex', gap: 16, fontFamily: "'Geist Mono'", fontSize: 11.5, color: 'var(--muted)' }}>
            <span><i style={{ display: 'inline-block', width: 9, height: 9, borderRadius: 2, marginRight: 6, background: 'var(--accent)' }} />Отклики</span>
            <span><i style={{ display: 'inline-block', width: 9, height: 9, borderRadius: 2, marginRight: 6, background: 'var(--accent2)' }} />Ответы</span>
          </div>
        }
      />
      {/* MOCK-MOCK: chart data points — replace with GET /api/v1/analytics/me/timeseries?metric=applications&period=week */}
      <div className="card-body">
        <svg className="chart" viewBox="0 0 600 200" role="img" aria-label="График откликов и ответов по дням">
          <line className="gline" x1="30" y1="20" x2="580" y2="20" />
          <line className="gline" x1="30" y1="70" x2="580" y2="70" />
          <line className="gline" x1="30" y1="120" x2="580" y2="120" />
          <line className="gline" x1="30" y1="170" x2="580" y2="170" />
          <polygon className="area" points="30,114 122,100 213,88 305,65 397,50 488,37 580,29 580,170 30,170" />
          <polyline className="line-sent" points="30,114 122,100 213,88 305,65 397,50 488,37 580,29" />
          <polyline className="line-rep" points="30,161 122,155 213,151 305,144 397,137 488,133 580,129" />
          <text className="axt" x="30" y="188">Пн</text>
          <text className="axt" x="120" y="188">Вт</text>
          <text className="axt" x="210" y="188">Ср</text>
          <text className="axt" x="302" y="188">Чт</text>
          <text className="axt" x="394" y="188">Пт</text>
          <text className="axt" x="485" y="188">Сб</text>
          <text className="axt" x="566" y="188">Вс</text>
        </svg>
      </div>
    </Card>
  );
}

// ─── Donut chart — application status breakdown ───────────────────────────────

function StatusDonut() {
  return (
    <Card>
      <CardHead title="Статусы откликов" />
      {/* MOCK-MOCK: donut values — replace with GET /api/v1/analytics/me/funnel?period=week */}
      <div className="donut-wrap">
        <svg width="132" height="132" viewBox="0 0 132 132">
          <circle cx="66" cy="66" r="54" fill="none" stroke="var(--surface2)" strokeWidth="16" />
          <g transform="rotate(-90 66 66)" fill="none" strokeWidth="16" strokeLinecap="butt">
            <circle cx="66" cy="66" r="54" stroke="var(--accent)" strokeDasharray="234.1 105.2" />
            <circle cx="66" cy="66" r="54" stroke="var(--ok)" strokeDasharray="83.8 255.5" strokeDashoffset="-234.1" />
            <circle cx="66" cy="66" r="54" stroke="var(--accent2)" strokeDasharray="21.4 317.9" strokeDashoffset="-317.9" />
          </g>
          <text x="66" y="62" textAnchor="middle" fontFamily="Geist" fontSize="26" fontWeight="600" fill="var(--ink)">142</text>
          <text x="66" y="80" textAnchor="middle" fontFamily="Geist Mono" fontSize="10" fill="var(--muted)">всего</text>
        </svg>
        <div className="dleg">
          <div className="r"><span className="sw" style={{ background: 'var(--accent)' }} /><span className="nm">Без ответа</span><span className="vv">98</span></div>
          <div className="r"><span className="sw" style={{ background: 'var(--ok)' }} /><span className="nm">Ответили</span><span className="vv">35</span></div>
          <div className="r"><span className="sw" style={{ background: 'var(--accent2)' }} /><span className="nm">Интервью</span><span className="vv">9</span></div>
        </div>
      </div>
    </Card>
  );
}

// ─── Platform effectiveness bar chart ────────────────────────────────────────

function PlatformCard() {
  return (
    <Card>
      <CardHead title="Эффективность площадок" actions={<Badge tone="faint">response-rate</Badge>} />
      {/* MOCK-MOCK: platform rates — replace with GET /api/v1/analytics/me/by-platform?period=week */}
      <div className="card-body" style={{ paddingTop: 8 }}>
        {MOCK_MOCK_platforms.map((p) => (
          <div key={p.name} className="prow">
            <span className="pn">{p.name}</span>
            <Progress value={p.rate} />
            <span className="pv">{p.rate}%</span>
          </div>
        ))}
      </div>
    </Card>
  );
}

// ─── Activity feed ────────────────────────────────────────────────────────────

function ActivityCard() {
  return (
    <Card>
      <CardHead
        title="Активность"
        actions={<Link to="/notifications" className="badge badge-blue">всё</Link>}
      />
      {/* MOCK-MOCK: activity items — replace with GET /api/v1/notifications?limit=4 */}
      <div className="feed">
        {MOCK_MOCK_feed.map((item, i) => (
          <div key={i} className="fitem">
            <span className={`fi ${item.tone}`}>{item.icon}</span>
            <div>
              <div className="ft">{item.text}</div>
              <div className="tm">{item.time}</div>
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}

// ─── Export icon ──────────────────────────────────────────────────────────────

function IconExport() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 3v12M8 11l4 4 4-4M4 19h16" />
    </svg>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function DashboardPage() {
  // isLoading would come from useDashboardOverview() once backend is ready.
  // For now all data is MOCK-MOCK; we show the full UI immediately.
  const isLoading = false;

  return (
    <>
      <PageHeader
        crumb="Обзор"
        title="С возвращением, Ибрагим"
        // MOCK-MOCK: displayName from GET /auth/me; date range from current week
        sub="12-18 июня · автопилот активен"
        actions={
          <>
            <Link to="/notifications" className="tbtn notif-btn" aria-label="Уведомления">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 0 1-3.4 0" />
              </svg>
              {/* MOCK-MOCK: unread count from GET /api/v1/notifications?unread=true */}
              <span className="notif-dot" />
            </Link>
            {/* MOCK-MOCK: export wires to GET /api/v1/analytics/me/timeseries export endpoint */}
            <Button trailingIcon={null}>
              <IconExport />
              Экспорт отчёта
            </Button>
          </>
        }
      />

      <AutopilotCard />

      {isLoading ? (
        <KpiSkeleton />
      ) : (
        <div className="kpis">
          {MOCK_MOCK_kpis.map((k) => (
            <Kpi key={k.id} label={k.label} value={k.value} icon={k.icon} sub={k.sub} />
          ))}
        </div>
      )}

      <div className="grid2">
        <ApplicationsChart />
        <StatusDonut />
      </div>

      <div className="grid2">
        <PlatformCard />
        <ActivityCard />
      </div>
    </>
  );
}
