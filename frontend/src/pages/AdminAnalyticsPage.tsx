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
import {
  useSuperadminOverview,
  useSuperadminUsers,
  useAdminAnalyticsByPlatform,
  useAdminAiOverview,
  useAdminAiByUser,
  useAdminAiEvents,
  useAdminAiLimits,
  useUpdateAdminAiLimits,
} from '@/lib/hooks/useSuperadmin';

// AdminAnalyticsPage - headline stats from GET /superadmin/overview.
// Platform stats from GET /superadmin/analytics/by-platform.
// AI usage from GET /superadmin/ai-analytics/overview + by-user + events.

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

// ─── Platform stats tab (GET /superadmin/analytics/by-platform) ──────────────

function PlatformStats() {
  const { data: envelope, isLoading, isError } = useAdminAnalyticsByPlatform();
  const platforms = envelope?.data?.platforms ?? [];

  return (
    <Card style={{ marginBottom: 18 }}>
      <div className="adm-card-core">
        <h2 className="adm-card-h">Источники</h2>
        <div className="adm-card-sub">отклики, ответы, reply-rate по площадкам</div>
        {isLoading && <Skeleton height={80} />}
        {isError && (
          <p style={{ color: 'var(--danger)', fontSize: 13 }}>Ошибка загрузки статистики площадок</p>
        )}
        {!isLoading && !isError && platforms.length === 0 && (
          <p style={{ color: 'var(--muted)', fontSize: 13, padding: '16px 0' }}>Нет данных по площадкам</p>
        )}
        {!isLoading && platforms.length > 0 && (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Площадка</th>
                  <th>Откликов</th>
                  <th>Ответов</th>
                  <th>Reply-rate</th>
                </tr>
              </thead>
              <tbody>
                {platforms.map((p) => (
                  <tr key={p.source}>
                    <td><b>{p.source}</b></td>
                    <td className="mono">{p.total}</td>
                    <td className="mono">{p.replies}</td>
                    <td className="mono">{(p.reply_rate * 100).toFixed(1)}%</td>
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

// ─── AI usage tab (GET /superadmin/ai-analytics/*) ───────────────────────────

function AiUsageStats() {
  const overviewQ = useAdminAiOverview();
  const byUserQ = useAdminAiByUser(20);
  const eventsQ = useAdminAiEvents(50);
  const limitsQ = useAdminAiLimits();
  const updateLimits = useUpdateAdminAiLimits();

  const overview = overviewQ.data?.data;
  const byUser = byUserQ.data?.data ?? [];
  const events = eventsQ.data?.data ?? [];
  const limits = limitsQ.data?.data;

  function patchLimit(field: string, value: number | boolean) {
    updateLimits.mutate({ [field]: value });
  }

  return (
    <div>
      <Card style={{ marginBottom: 18 }}>
        <div className="adm-card-core">
          <h2 className="adm-card-h">Лимиты платформенного AI</h2>
          <div className="adm-card-sub">применяются только к fallback-ключу платформы, не к личным ключам пользователей</div>
          {limitsQ.isLoading ? (
            <Skeleton height={70} />
          ) : limits ? (
            <div className="form-grid2" style={{ marginTop: 12 }}>
              <label className="set-row" style={{ margin: 0 }}>
                <div><div className="lbl">Лимитер включён</div></div>
                <input type="checkbox" checked={limits.enabled} onChange={(e) => patchLimit('enabled', e.target.checked)} />
              </label>
              {[
                ['daily_calls_per_user', 'Вызовов в день', limits.daily_calls_per_user],
                ['daily_input_chars_per_user', 'Входных символов в день', limits.daily_input_chars_per_user],
                ['daily_output_chars_per_user', 'Выходных символов в день', limits.daily_output_chars_per_user],
              ].map(([field, label, value]) => (
                <label key={field} className="input-wrap">
                  <span className="input-label">{label}</span>
                  <input
                    className="input"
                    type="number"
                    min={0}
                    value={Number(value)}
                    onChange={(e) => patchLimit(String(field), Number(e.target.value))}
                    disabled={updateLimits.isPending}
                  />
                </label>
              ))}
            </div>
          ) : (
            <p style={{ color: 'var(--danger)', fontSize: 13 }}>Не удалось загрузить лимиты</p>
          )}
        </div>
      </Card>

      <Card style={{ marginBottom: 18 }}>
        <div className="adm-card-core">
          <h2 className="adm-card-h">AI usage - обзор</h2>
          <div className="adm-card-sub">вызовы, объём ввода/вывода</div>
          {overviewQ.isLoading ? (
            <Skeleton height={70} />
          ) : overview ? (
            <div className="adm-kpis" style={{ marginBottom: 0 }}>
              <AdminKpiCard item={{ label: 'Вызовов', value: String(overview.total_calls), delta: `${overview.failed_calls} ошибок`, up: overview.failed_calls === 0 }} />
              <AdminKpiCard item={{ label: 'Входные символы', value: String(overview.input_chars), delta: `${overview.tokens_in} токенов`, up: true }} />
              <AdminKpiCard item={{ label: 'Выходные символы', value: String(overview.output_chars), delta: `${overview.tokens_out} токенов`, up: true }} />
              <AdminKpiCard item={{ label: 'Ключ платформы', value: String(overview.platform_key_calls), delta: 'запасных вызовов', up: true }} />
            </div>
          ) : overviewQ.isError ? (
            <p style={{ color: 'var(--danger)', fontSize: 13 }}>Ошибка загрузки AI-статистики</p>
          ) : (
            <p style={{ color: 'var(--muted)', fontSize: 13 }}>Нет данных</p>
          )}
        </div>
      </Card>

      <Card style={{ marginBottom: 18 }}>
        <div className="adm-card-core">
          <h2 className="adm-card-h">Топ пользователей по AI</h2>
          <div className="adm-card-sub">расход вызовов и токенов на пользователя</div>
          {byUserQ.isLoading ? (
            <Skeleton height={80} />
          ) : byUser.length === 0 ? (
            <p style={{ color: 'var(--muted)', fontSize: 13 }}>Нет данных по пользователям</p>
          ) : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Email</th>
                    <th>Вызовов</th>
                    <th>Входные символы</th>
                    <th>Выходные символы</th>
                  </tr>
                </thead>
                <tbody>
                  {byUser.map((u, i) => (
                    <tr key={u.user_id ?? i}>
                      <td>{u.email ?? '-'}</td>
                      <td className="mono">{u.calls}</td>
                      <td className="mono">{u.input_chars}</td>
                      <td className="mono">{u.output_chars}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </Card>

      <Card>
        <div className="adm-card-core">
          <h2 className="adm-card-h">Последние AI-вызовы</h2>
          <div className="adm-card-sub">задача, провайдер, модель, latency</div>
          {eventsQ.isLoading ? (
            <Skeleton height={80} />
          ) : events.length === 0 ? (
            <p style={{ color: 'var(--muted)', fontSize: 13 }}>Вызовов пока нет</p>
          ) : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Задача</th>
                    <th>Пользователь</th>
                    <th>Провайдер</th>
                    <th>Модель</th>
                    <th>IO</th>
                    <th>Задержка</th>
                    <th>Статус</th>
                  </tr>
                </thead>
                <tbody>
                  {events.map((event) => (
                    <tr key={event.id}>
                      <td>{event.task}</td>
                      <td>{event.email ?? '-'}</td>
                      <td>{event.provider}</td>
                      <td className="mono">{event.model}</td>
                      <td className="mono">{event.input_chars}/{event.output_chars}</td>
                      <td className="mono">{event.latency_ms} ms</td>
                      <td>{event.ok ? <Badge tone="green">ok</Badge> : <Badge tone="red">{event.error_code ?? 'error'}</Badge>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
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
