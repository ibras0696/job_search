import { useState } from 'react';
import {
  Users,
  ArrowUp,
  ArrowDown,
  Lightning,
  Funnel,
  Globe,
  Robot,
  Check,
  X,
  Prohibit,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Card, Badge, Skeleton } from '@/components/ui';

// AdminAnalyticsPage - 1:1 with design/app/admin.html (TZ section 22.1).
// No dedicated admin analytics backend yet (§12.4 planned for Wave G).
// ALL data below is MOCK-MOCK per TZ section 23.
// Replace with GET /api/v1/admin/analytics/* when backend is ready.

// ─── MOCK-MOCK: global KPIs ─────────────────────────────────────────────────
// Replace with GET /api/v1/admin/analytics/overview
const MOCK_MOCK_kpis = [
  { label: 'Пользователи', value: '1 248', delta: '+36 за неделю', up: true },
  { label: 'Активные DAU', value: '412', delta: '+8%', up: true },
  { label: 'Откликов сегодня', value: '3 904', delta: '+14%', up: true },
  { label: 'AI-вызовы', value: '21k', delta: '0.3% ошибок', up: true },
];

// ─── MOCK-MOCK: users table ──────────────────────────────────────────────────
// Replace with GET /api/v1/admin/analytics/users
const MOCK_MOCK_users = [
  { initials: 'ИК', name: 'Ибрагим К.', status: 'active', apps: 214, color: '#cdfb45' },
  { initials: 'ЕЛ', name: 'Елена Л.', status: 'active', apps: 156, color: '#7fe0a0' },
  { initials: 'МК', name: 'Мария К.', status: 'pending', apps: 0, color: '#ffd166' },
  { initials: 'СБ', name: 'spam_bot', status: 'blocked', apps: 0, color: '#ff8b8b' },
  { initials: 'АН', name: 'Антон Н.', status: 'active', apps: 98, color: '#7fe0a0' },
];

// ─── MOCK-MOCK: moderation queue ────────────────────────────────────────────
// Replace with GET /api/v1/admin/moderation/requests?status=pending
const MOCK_MOCK_queue = [
  { initials: 'АП', name: 'Анна Петрова', email: 'anna@mail.com', ago: '2 мин назад', color: '#cdfb45' },
  { initials: 'ДС', name: 'Дмитрий Седов', email: 'd.sedov@gmail.com', ago: '18 мин назад', color: '#7fe0a0' },
  { initials: 'МК', name: 'Мария Котова', email: 'm.kotova@list.ru', ago: '1 ч назад', color: '#ffd166' },
  { initials: 'ИВ', name: 'Игорь Власов', email: 'spam_2241@temp.io', ago: '1 ч назад', color: '#ff8b8b' },
];

// ─── MOCK-MOCK: security events ─────────────────────────────────────────────
// Replace with GET /api/v1/admin/analytics/overview (security section)
const MOCK_MOCK_secEvents = [
  { kind: 'danger', icon: 'warn', title: '5 неудачных входов', sub: 'd.sedov', detail: 'IP 91.214.x.x', ago: '3 мин назад', tag: 'high' },
  { kind: 'warn', icon: 'key', title: 'Добавлен AI-ключ', sub: 'Ибрагим К.', detail: 'provider: anthropic', ago: '22 мин назад', tag: 'info' },
  { kind: 'ok', icon: 'check', title: 'Пользователь одобрен', sub: 'Елена Л.', detail: 'by admin', ago: '1 ч назад', tag: 'ok' },
  { kind: 'danger', icon: 'block', title: 'Аккаунт в чёрном списке', sub: 'spam_2241', detail: 'rate-limit abuse', ago: '2 ч назад', tag: 'blocked' },
];

// ─── MOCK-MOCK: platform stats ───────────────────────────────────────────────
// Replace with GET /api/v1/admin/analytics/platforms
const MOCK_MOCK_platforms = [
  { source: 'hh.ru', vacancies: '12 400', apps: '3 120', resp_rate: '38%', users: 890 },
  { source: 'SuperJob', vacancies: '4 200', apps: '980', resp_rate: '29%', users: 420 },
  { source: 'RemoteOK', vacancies: '1 880', apps: '-', resp_rate: '-', users: 210 },
];

// ─── MOCK-MOCK: AI usage ──────────────────────────────────────────────────────
// Replace with GET /api/v1/admin/analytics/platforms (ai_usage section)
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

// ─── KPI card ────────────────────────────────────────────────────────────────

function AdminKpiCard({ item, delay = 0 }: { item: typeof MOCK_MOCK_kpis[0]; delay?: number }) {
  return (
    <div className="adm-kpi" style={{ animationDelay: `${delay}ms` }} data-mock="MOCK-MOCK">
      <div className="adm-kpi-inner">
        <div className="adm-kpi-l">{item.label}</div>
        <div className="adm-kpi-v mono">{item.value}</div>
        <div className={`adm-kpi-d mono ${item.up ? 'up' : 'dn'}`}>
          {item.up ? <ArrowUp size={10} weight="bold" /> : <ArrowDown size={10} weight="bold" />}
          {item.delta}
        </div>
      </div>
    </div>
  );
}

// ─── Moderation queue ────────────────────────────────────────────────────────

function ModerationQueue() {
  const [done, setDone] = useState<Record<number, string>>({});

  return (
    // MOCK-MOCK: moderation queue - replace with GET /api/v1/admin/moderation/requests
    <Card data-mock="MOCK-MOCK">
      <div className="adm-card-core">
        <h2 className="adm-card-h">Модерация регистраций</h2>
        <div className="adm-card-sub">одобрить - отклонить - в чёрный список</div>
        {MOCK_MOCK_queue.map((u, i) => (
          <div key={i} className="adm-mod">
            <div
              className="adm-mav"
              style={{ background: `linear-gradient(135deg,${u.color},${u.color}88)` }}
            >
              {u.initials}
            </div>
            <div className="adm-mt">
              <b>{u.name}</b>
              <small>{u.email} - {u.ago}</small>
            </div>
            <div className="adm-mbs">
              {done[i] === 'ok' ? (
                <span className="adm-done badge-green"><Check size={13} /></span>
              ) : done[i] === 'no' ? (
                <span className="adm-done badge-warn"><X size={13} /></span>
              ) : done[i] === 'bn' ? (
                <span className="adm-done badge-red"><Prohibit size={13} /></span>
              ) : (
                <>
                  <button className="adm-mb adm-mb-ok" onClick={() => setDone((d) => ({ ...d, [i]: 'ok' }))} aria-label="Одобрить"><Check size={14} /></button>
                  <button className="adm-mb adm-mb-no" onClick={() => setDone((d) => ({ ...d, [i]: 'no' }))} aria-label="Отклонить"><X size={14} /></button>
                  <button className="adm-mb adm-mb-bn" onClick={() => setDone((d) => ({ ...d, [i]: 'bn' }))} aria-label="В чёрный список"><Prohibit size={14} /></button>
                </>
              )}
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}

// ─── Users table ─────────────────────────────────────────────────────────────

function UsersTable() {
  return (
    // MOCK-MOCK: users table - replace with GET /api/v1/admin/analytics/users
    <Card data-mock="MOCK-MOCK">
      <div className="adm-card-core">
        <h2 className="adm-card-h">Пользователи</h2>
        <div className="adm-card-sub">контроль доступа и статусов</div>
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Пользователь</th>
                <th>Статус</th>
                <th>Откликов</th>
              </tr>
            </thead>
            <tbody>
              {MOCK_MOCK_users.map((u) => (
                <tr key={u.name}>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                      <div
                        className="av av-sm"
                        style={{ background: `linear-gradient(135deg,${u.color},${u.color}88)`, color: 'var(--ink)' }}
                      >
                        {u.initials}
                      </div>
                      {u.name}
                    </div>
                  </td>
                  <td>
                    <Badge
                      tone={
                        u.status === 'active' ? 'green' : u.status === 'pending' ? 'warn' : 'red'
                      }
                    >
                      {u.status}
                    </Badge>
                  </td>
                  <td className="mono">{u.apps > 0 ? u.apps : '-'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </Card>
  );
}

// ─── Security events ─────────────────────────────────────────────────────────

function SecurityEvents() {
  return (
    // MOCK-MOCK: security events - replace with GET /api/v1/admin/analytics/overview
    <Card data-mock="MOCK-MOCK">
      <div className="adm-card-core">
        <h2 className="adm-card-h">События безопасности</h2>
        <div className="adm-card-sub">аудит и подозрительная активность</div>
        {MOCK_MOCK_secEvents.map((ev, i) => (
          <div key={i} className="adm-sec-i">
            <div className={`adm-si adm-si-${ev.kind}`}>
              {ev.icon === 'check' ? <Check size={15} /> : ev.icon === 'block' ? <Prohibit size={15} /> : <Lightning size={15} />}
            </div>
            <div className="adm-sx">
              <b>{ev.title}</b> - {ev.sub}
              <small>{ev.detail} - {ev.ago}</small>
            </div>
            <Badge tone={ev.tag === 'ok' ? 'green' : ev.tag === 'info' ? 'warn' : ev.tag === 'high' || ev.tag === 'blocked' ? 'red' : 'faint'}>{ev.tag}</Badge>
          </div>
        ))}
      </div>
    </Card>
  );
}

// ─── Platform stats tab ──────────────────────────────────────────────────────

function PlatformStats() {
  return (
    // MOCK-MOCK: platform stats - replace with GET /api/v1/admin/analytics/platforms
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

// ─── AI usage tab ────────────────────────────────────────────────────────────

function AiUsageStats() {
  return (
    // MOCK-MOCK: AI usage - replace with GET /api/v1/admin/analytics/platforms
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

// ─── Overview skeleton ───────────────────────────────────────────────────────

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

// ─── Root page ───────────────────────────────────────────────────────────────

export function AdminAnalyticsPage() {
  const [tab, setTab] = useState<TabId>('overview');
  const [period, setPeriod] = useState('week');
  // MOCK-MOCK: isLoading simulation - remove when real API is connected
  const MOCK_MOCK_isLoading = false;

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

      {/* KPI row - shown on all tabs */}
      {/* MOCK-MOCK: admin KPIs - replace with GET /api/v1/admin/analytics/overview */}
      {MOCK_MOCK_isLoading ? (
        <KpiSkeleton />
      ) : (
        <div className="adm-kpis" data-mock="MOCK-MOCK">
          {MOCK_MOCK_kpis.map((k, i) => (
            <AdminKpiCard key={k.label} item={k} delay={i * 50} />
          ))}
        </div>
      )}

      {/* Tab content */}
      {tab === 'overview' && (
        <div className="adm-cols">
          <ModerationQueue />
          <UsersTable />
          <div style={{ gridColumn: '1 / -1' }}>
            <SecurityEvents />
          </div>
        </div>
      )}

      {tab === 'users' && <UsersTable />}
      {tab === 'platforms' && <PlatformStats />}
      {tab === 'ai' && <AiUsageStats />}
    </>
  );
}
