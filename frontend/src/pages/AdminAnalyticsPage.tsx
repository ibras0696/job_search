import { useState } from 'react';
import {
  Users,
  ArrowUp,
  Funnel,
  Globe,
  Robot,
  Briefcase,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Card, Badge, Skeleton } from '@/components/ui';
import { useSuperadminOverview, useSuperadminUsers } from '@/lib/hooks/useSuperadmin';

// AdminAnalyticsPage - headline stats from GET /superadmin/overview.
// Charts (time-series, per-platform, AI usage) have no backend endpoint ->
// those sections stay MOCK-MOCK per API_CONTRACT.md "No endpoint exists".

// ─── MOCK-MOCK: platform stats ───────────────────────────────────────────────
// Reason: no /analytics/by-platform or /superadmin/platforms endpoint exists.
const MOCK_MOCK_platforms = [
  { source: 'hh.ru', vacancies: '12 400', apps: '3 120', resp_rate: '38%', users: 890 },
  { source: 'SuperJob', vacancies: '4 200', apps: '980', resp_rate: '29%', users: 420 },
  { source: 'RemoteOK', vacancies: '1 880', apps: '-', resp_rate: '-', users: 210 },
];

// ─── MOCK-MOCK: AI usage ──────────────────────────────────────────────────────
// Reason: no /superadmin/ai-usage or /analytics/ai endpoint exists.
const MOCK_MOCK_aiUsage = [
  { provider: 'OpenAI', calls: '14 200', errors: '0.2%', latency: '820ms' },
  { provider: 'Anthropic', calls: '5 100', errors: '0.1%', latency: '1 200ms' },
  { provider: 'DeepSeek', calls: '1 700', errors: '0.6%', latency: '940ms' },
];

// ─── Period selector ─────────────────────────────────────────────────────────

const PERIODS = [
  { id: 'day', label: 'Сегодня' },
  { id: 'week', label: 'Неделя' },
  { id: 'month', label: 'Месяц' },
];

// ─── Tab IDs ─────────────────────────────────────────────────────────────────

type TabId = 'overview' | 'users' | 'platforms' | 'ai';

// ─── Overview KPI skeleton ───────────────────────────────────────────────────

function KpiSkeleton() {
  return (
    <div className="adm-kpis">
      {[0, 1, 2, 3].map((i) => (
        <div key={i} className="adm-kpi">
          <div className="adm-kpi-inner">
            <Skeleton height={11} width="60%" />
            <Skeleton height={32} width="45%" style={{ margin: '10px 0 7px' }} />
            <Skeleton height={11} width="35%" />
          </div>
        </div>
      ))}
    </div>
  );
}

// ─── Real KPI card (live data from /superadmin/overview) ────────────────────

interface KpiItem {
  label: string;
  value: string;
  delta: string;
  up: boolean;
}

function AdminKpiCard({ item, delay = 0 }: { item: KpiItem; delay?: number }) {
  return (
    <div className="adm-kpi" style={{ animationDelay: `${delay}ms` }}>
      <div className="adm-kpi-inner">
        <div className="adm-kpi-l">{item.label}</div>
        <div className="adm-kpi-v mono">{item.value}</div>
        <div className={`adm-kpi-d mono ${item.up ? 'up' : 'dn'}`}>
          <ArrowUp size={10} weight="bold" />
          {item.delta}
        </div>
      </div>
    </div>
  );
}

// ─── Users table (real data from /superadmin/users) ──────────────────────────

function UsersTable() {
  const { data: envelope, isLoading, isError } = useSuperadminUsers({ limit: 50 });
  const users = envelope?.data?.items ?? [];

  return (
    <Card>
      <div className="adm-card-core">
        <h2 className="adm-card-h">Пользователи</h2>
        <div className="adm-card-sub">контроль доступа и статусов</div>
        {isLoading && (
          <div style={{ padding: '16px 0' }}>
            <Skeleton height={14} width="100%" style={{ marginBottom: 8 }} />
            <Skeleton height={14} width="80%" style={{ marginBottom: 8 }} />
            <Skeleton height={14} width="90%" />
          </div>
        )}
        {isError && (
          <p style={{ color: 'var(--danger)', fontSize: 13 }}>Ошибка загрузки пользователей</p>
        )}
        {!isLoading && !isError && users.length === 0 && (
          <p style={{ color: 'var(--muted)', fontSize: 13, padding: '16px 0' }}>Нет пользователей</p>
        )}
        {!isLoading && users.length > 0 && (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Email</th>
                  <th>Статус</th>
                  <th>Роль</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id}>
                    <td>{u.display_name ? `${u.display_name} (${u.email})` : u.email}</td>
                    <td>
                      <Badge
                        tone={
                          u.status === 'active' ? 'green' : u.status === 'pending' ? 'warn' : 'red'
                        }
                      >
                        {u.status}
                      </Badge>
                    </td>
                    <td className="mono" style={{ color: 'var(--muted)' }}>{u.role}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </Card>
  );
}

// ─── Platform stats tab (MOCK-MOCK: no endpoint) ─────────────────────────────

function PlatformStats() {
  return (
    // MOCK-MOCK: no /analytics/by-platform or /superadmin/platforms endpoint exists (API_CONTRACT.md)
    <div data-mock="MOCK-MOCK">
      <Card style={{ marginBottom: 18 }}>
        <div className="adm-card-core">
          <h2 className="adm-card-h">Источники</h2>
          <div className="adm-card-sub">вакансии, отклики, response-rate, пользователи</div>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Площадка</th>
                  <th>Вакансий</th>
                  <th>Откликов</th>
                  <th>Resp-rate</th>
                  <th>Пользователей</th>
                </tr>
              </thead>
              <tbody>
                {MOCK_MOCK_platforms.map((p) => (
                  <tr key={p.source}>
                    <td><b>{p.source}</b></td>
                    <td className="mono">{p.vacancies}</td>
                    <td className="mono">{p.apps}</td>
                    <td className="mono">{p.resp_rate}</td>
                    <td className="mono">{p.users}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </Card>
    </div>
  );
}

// ─── AI usage tab (MOCK-MOCK: no endpoint) ───────────────────────────────────

function AiUsageStats() {
  return (
    // MOCK-MOCK: no /superadmin/ai-usage or /analytics/ai endpoint exists (API_CONTRACT.md)
    <div data-mock="MOCK-MOCK">
      <Card style={{ marginBottom: 18 }}>
        <div className="adm-card-core">
          <h2 className="adm-card-h">AI-провайдеры</h2>
          <div className="adm-card-sub">вызовы, ошибки, латентность</div>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Провайдер</th>
                  <th>Вызовов</th>
                  <th>Ошибок</th>
                  <th>Ср. латентность</th>
                </tr>
              </thead>
              <tbody>
                {MOCK_MOCK_aiUsage.map((a) => (
                  <tr key={a.provider}>
                    <td><b>{a.provider}</b></td>
                    <td className="mono">{a.calls}</td>
                    <td className="mono">{a.errors}</td>
                    <td className="mono">{a.latency}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </Card>
    </div>
  );
}

// ─── Root page ───────────────────────────────────────────────────────────────

export function AdminAnalyticsPage() {
  const [tab, setTab] = useState<TabId>('overview');
  const [period, setPeriod] = useState('week');

  const { data: overviewEnvelope, isLoading: overviewLoading } = useSuperadminOverview();
  const overview = overviewEnvelope?.data;

  // Build real KPI cards from /superadmin/overview
  const kpis: KpiItem[] = overview
    ? [
        { label: 'Всего пользователей', value: String(overview.total_users), delta: `${overview.pending_users} ожидают`, up: true },
        { label: 'Активные', value: String(overview.active_users), delta: 'active', up: true },
        { label: 'Заблокированные', value: String(overview.blocked_users), delta: 'blocked', up: false },
        { label: 'Всего откликов', value: String(overview.total_applications), delta: 'total applications', up: true },
      ]
    : [];

  const tabs: { id: TabId; label: string; icon: typeof Users }[] = [
    { id: 'overview', label: 'Обзор', icon: Globe },
    { id: 'users', label: 'Пользователи', icon: Users },
    { id: 'platforms', label: 'Площадки', icon: Funnel },
    { id: 'ai', label: 'AI', icon: Robot },
  ];

  return (
    <>
      <PageHeader
        crumb="Суперадмин"
        title="Аналитика"
        sub="пользователи, лиды, платформы"
        actions={
          <div className="adm-period-seg">
            {PERIODS.map((p) => (
              <button
                key={p.id}
                className={period === p.id ? 'on' : ''}
                onClick={() => setPeriod(p.id)}
              >
                {p.label}
              </button>
            ))}
          </div>
        }
      />

      {/* Tab bar */}
      <div className="adm-tabs" style={{ marginBottom: 22 }}>
        {tabs.map((t) => (
          <button
            key={t.id}
            className={`adm-tab ${tab === t.id ? 'act' : ''}`}
            onClick={() => setTab(t.id)}
          >
            <t.icon size={15} />
            {t.label}
          </button>
        ))}
      </div>

      {/* KPI row - live from GET /superadmin/overview */}
      {overviewLoading ? (
        <KpiSkeleton />
      ) : overview ? (
        <div className="adm-kpis">
          {kpis.map((k, i) => (
            <AdminKpiCard key={k.label} item={k} delay={i * 50} />
          ))}
        </div>
      ) : (
        <Card style={{ padding: '20px 24px', marginBottom: 18 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12, color: 'var(--muted)' }}>
            <Briefcase size={20} color="var(--faint)" />
            <span style={{ fontSize: 13 }}>Нет данных обзора</span>
          </div>
        </Card>
      )}

      {/* Tab content */}
      {tab === 'overview' && (
        <div className="adm-cols">
          <UsersTable />
        </div>
      )}

      {tab === 'users' && <UsersTable />}
      {tab === 'platforms' && <PlatformStats />}
      {tab === 'ai' && <AiUsageStats />}
    </>
  );
}
