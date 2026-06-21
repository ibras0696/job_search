import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Card, CardHead, Kpi, Progress, Skeleton, Toggle } from '@/components/ui';
import { useState } from 'react';
import { useDashboardOverview, useDashboardFunnel } from '@/lib/hooks/useDashboard';

// DashboardPage - wired to real backend per API_CONTRACT.md.
// KPI cards: GET /analytics/overview
// Funnel strip: GET /applications/funnel
// MOCK-MOCK blocks are marked with reason comments.

// ─── MOCK-MOCK: platform platform effectiveness - no /analytics/by-platform endpoint ─
const MOCK_MOCK_platforms = [
  { name: 'hh.ru', rate: 34 },
  { name: 'SuperJob', rate: 28 },
  { name: 'Avito', rate: 19 },
] as const;

// ─── MOCK-MOCK: activity feed - notifications wiring is outside this task's scope ─
type FeedTone = 'ok' | 'ac' | 'wn';
const MOCK_MOCK_feed: { tone: FeedTone; text: React.ReactNode; time: string; icon: React.ReactNode }[] = [
  {
    tone: 'ac',
    text: <><b>Activity</b> feed will appear here</>,
    time: 'pending real data',
    icon: <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2Z" /></svg>,
  },
];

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

// ─── Autopilot status card (MOCK-MOCK: no /autopilot endpoint) ───────────────

function AutopilotCard() {
  // MOCK-MOCK: autopilot state - no /autopilot endpoint per API_CONTRACT.md
  const [active, setActive] = useState(false);

  return (
    <Card className="autopilot">
      <span className="ap-ic">
        <svg viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M13 3L4 14h7l-1 7 10-12h-7l0-6Z" />
        </svg>
      </span>
      <div style={{ flex: 1 }}>
        <div className="ap-t">Autopilot {active ? 'active' : 'disabled'}</div>
        {/* MOCK-MOCK: autopilot stats - no /autopilot endpoint per API_CONTRACT.md */}
        <div className="ap-d">configure to enable auto-sending</div>
      </div>
      <Link to="/autopilot" className="btn btn-secondary btn-sm">Configure</Link>
      <Toggle checked={active} onChange={setActive} ariaLabel="Toggle autopilot" />
    </Card>
  );
}

// ─── Applications line chart (MOCK-MOCK: no timeseries endpoint) ──────────────

function ApplicationsChart() {
  return (
    <Card>
      <CardHead
        title="Applications and replies"
        actions={
          <div style={{ display: 'flex', gap: 16, fontFamily: "'Geist Mono'", fontSize: 11.5, color: 'var(--muted)' }}>
            <span><i style={{ display: 'inline-block', width: 9, height: 9, borderRadius: 2, marginRight: 6, background: 'var(--accent)' }} />Sent</span>
            <span><i style={{ display: 'inline-block', width: 9, height: 9, borderRadius: 2, marginRight: 6, background: 'var(--accent2)' }} />Replies</span>
          </div>
        }
      />
      {/* MOCK-MOCK: timeseries chart - no /analytics/timeseries endpoint per API_CONTRACT.md */}
      <div className="card-body">
        <svg className="chart" viewBox="0 0 600 200" role="img" aria-label="Applications and replies over time (sample)">
          <line className="gline" x1="30" y1="20" x2="580" y2="20" />
          <line className="gline" x1="30" y1="70" x2="580" y2="70" />
          <line className="gline" x1="30" y1="120" x2="580" y2="120" />
          <line className="gline" x1="30" y1="170" x2="580" y2="170" />
          <polygon className="area" points="30,170 580,170 580,170 30,170" />
          <text className="axt" x="30" y="188">Mon</text>
          <text className="axt" x="120" y="188">Tue</text>
          <text className="axt" x="210" y="188">Wed</text>
          <text className="axt" x="302" y="188">Thu</text>
          <text className="axt" x="394" y="188">Fri</text>
          <text className="axt" x="485" y="188">Sat</text>
          <text className="axt" x="566" y="188">Sun</text>
          <text x="305" y="100" textAnchor="middle" fontFamily="Geist" fontSize="12" fill="var(--muted)">No timeseries data available yet</text>
        </svg>
      </div>
    </Card>
  );
}

// ─── Status donut - built from real funnel counts ─────────────────────────────

interface StatusDonutProps {
  total: number;
  replied: number;
  invited: number;
}

function StatusDonut({ total, replied, invited }: StatusDonutProps) {
  const noReply = Math.max(0, total - replied - invited);
  const R = 54;
  const C = 2 * Math.PI * R;

  const segments =
    total === 0
      ? []
      : [
          { value: noReply, color: 'var(--accent)' },
          { value: replied, color: 'var(--ok)' },
          { value: invited, color: 'var(--accent2)' },
        ];

  let offset = 0;

  return (
    <Card>
      <CardHead title="Application statuses" />
      <div className="donut-wrap">
        <svg width="132" height="132" viewBox="0 0 132 132">
          <circle cx="66" cy="66" r={R} fill="none" stroke="var(--surface2)" strokeWidth="16" />
          {total === 0 ? null : (
            <g transform="rotate(-90 66 66)" fill="none" strokeWidth="16" strokeLinecap="butt">
              {segments.map((seg, i) => {
                const len = C * (seg.value / total);
                const el = (
                  <circle
                    key={i}
                    cx="66"
                    cy="66"
                    r={R}
                    fill="none"
                    stroke={seg.color}
                    strokeDasharray={`${len} ${C - len}`}
                    strokeDashoffset={-offset}
                  />
                );
                offset += len;
                return el;
              })}
            </g>
          )}
          <text x="66" y="62" textAnchor="middle" fontFamily="Geist" fontSize="26" fontWeight="600" fill="var(--ink)">{total}</text>
          <text x="66" y="80" textAnchor="middle" fontFamily="Geist Mono" fontSize="10" fill="var(--muted)">total</text>
        </svg>
        <div className="dleg">
          <div className="r"><span className="sw" style={{ background: 'var(--accent)' }} /><span className="nm">No reply</span><span className="vv">{noReply}</span></div>
          <div className="r"><span className="sw" style={{ background: 'var(--ok)' }} /><span className="nm">Replied</span><span className="vv">{replied}</span></div>
          <div className="r"><span className="sw" style={{ background: 'var(--accent2)' }} /><span className="nm">Invited</span><span className="vv">{invited}</span></div>
        </div>
      </div>
    </Card>
  );
}

// ─── Platform effectiveness (MOCK-MOCK: no by-platform endpoint) ──────────────

function PlatformCard() {
  return (
    <Card>
      <CardHead title="Platform effectiveness" actions={<Badge tone="faint">response-rate</Badge>} />
      {/* MOCK-MOCK: platform rates - no /analytics/by-platform endpoint per API_CONTRACT.md */}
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

// ─── Activity feed (MOCK-MOCK: out-of-scope for this task) ───────────────────

function ActivityCard() {
  return (
    <Card>
      <CardHead
        title="Activity"
        actions={<Link to="/notifications" className="badge badge-blue">all</Link>}
      />
      {/* MOCK-MOCK: activity feed - notifications wiring is outside scope of this task */}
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
  const { data: overviewEnv, isLoading: loadingOverview } = useDashboardOverview();
  const { data: funnelEnv, isLoading: loadingFunnel } = useDashboardFunnel();

  const overview = overviewEnv?.data;
  const funnel = funnelEnv?.data;
  const isLoading = loadingOverview || loadingFunnel;

  // Build KPI items from real data
  const kpis = overview
    ? [
        {
          id: 'sent',
          label: 'Applications sent',
          value: overview.total_applications,
          sub: <>{overview.active_searches} active searches</>,
          icon: (
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M13 3L4 14h7l-1 7 10-12h-7l0-6Z" />
            </svg>
          ),
        },
        {
          id: 'replies',
          label: 'Responses',
          value: overview.responses,
          sub: <><span className="up">{Math.round(overview.response_rate * 100)}%</span> response rate</>,
          icon: (
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2Z" />
            </svg>
          ),
        },
        {
          id: 'invited',
          label: 'Invited',
          value: funnel?.counts.invited ?? 0,
          sub: <>from {funnel?.counts.replied ?? 0} replies</>,
          icon: (
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 3l2.5 5 5.5.8-4 3.9 1 5.5L12 16l-5 2.7 1-5.5-4-3.9 5.5-.8Z" />
            </svg>
          ),
        },
        {
          id: 'active',
          label: 'Active searches',
          value: overview.active_searches,
          sub: 'running now',
          icon: (
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M21 12a9 9 0 1 1-9-9" /><path d="M12 7v5l3 2" />
            </svg>
          ),
        },
      ]
    : null;

  return (
    <>
      <PageHeader
        crumb="Overview"
        title="Dashboard"
        sub="Real-time data from backend"
        actions={
          <>
            <Link to="/notifications" className="tbtn notif-btn" aria-label="Notifications">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                <path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 0 1-3.4 0" />
              </svg>
              <span className="notif-dot" />
            </Link>
            {/* MOCK-MOCK: export - no export endpoint per API_CONTRACT.md */}
            <Button trailingIcon={null}>
              <IconExport />
              Export report
            </Button>
          </>
        }
      />

      <AutopilotCard />

      {isLoading ? (
        <KpiSkeleton />
      ) : kpis === null ? (
        <div className="kpis" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 32, color: 'var(--muted)', fontSize: 14 }}>
          No data yet - start searching and applying to see your KPIs here.
        </div>
      ) : (
        <div className="kpis">
          {kpis.map((k) => (
            <Kpi key={k.id} label={k.label} value={k.value} icon={k.icon} sub={k.sub} />
          ))}
        </div>
      )}

      <div className="grid2">
        <ApplicationsChart />
        <StatusDonut
          total={overview?.total_applications ?? 0}
          replied={funnel?.counts.replied ?? 0}
          invited={funnel?.counts.invited ?? 0}
        />
      </div>

      <div className="grid2">
        <PlatformCard />
        <ActivityCard />
      </div>
    </>
  );
}
