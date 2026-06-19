import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  Key,
  Lock,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Card, CardHead, Select } from '@/components/ui';

// ─── AdminUserPage - 1:1 with design/app/admin-user.html ─────────────────────
// All user data is MOCK-MOCK (TZ §23) until GET /api/v1/admin/users/{id} lands.

// ─── Types ────────────────────────────────────────────────────────────────────

type UserStatus = 'active' | 'pending' | 'blocked';

interface AdminUserDetail {
  id: string;
  initials: string;
  email: string;
  displayName: string;
  role: string;
  status: UserStatus;
  registeredAt: string;
  lastLogin: string;
  consentVersion: string;
  credentialsCount: number;
}

interface UserKpi {
  value: number;
  label: string;
}

interface FunnelStep {
  value: number;
  label: string;
  barColor: string;
  barOpacity?: number;
}

interface ActivityEntry {
  id: string;
  time: string;
  text: string;
}

// ─── MOCK-MOCK user profile - replace with GET /api/v1/admin/users/{id} ───────
const MOCK_MOCK_user: AdminUserDetail = {
  id: 'u_8f2a_c1',
  initials: 'ИА',
  email: 'davea5201@zohomail.com',
  displayName: 'Ибрагим А.',
  role: 'seeker',
  status: 'active',
  registeredAt: '12.04.2026',
  lastLogin: 'сегодня 09:14',
  consentVersion: '152-ФЗ v3',
  credentialsCount: 3,
};

// ─── MOCK-MOCK KPIs - replace with GET /api/v1/admin/users/{id}/kpis ─────────
const MOCK_MOCK_kpis: UserKpi[] = [
  { value: 142, label: 'Откликов' },
  { value: 44, label: 'Ответов' },
  { value: 9, label: 'Интервью' },
  { value: 318, label: 'AI-вызовов' },
];

// ─── MOCK-MOCK funnel - replace with GET /api/v1/admin/users/{id}/funnel ──────
const MOCK_MOCK_funnel: FunnelStep[] = [
  { value: 142, label: 'Отправлено', barColor: 'var(--accent)' },
  { value: 98, label: 'Просмотр', barColor: 'var(--accent)', barOpacity: 0.7 },
  { value: 44, label: 'Ответы', barColor: 'var(--accent2)' },
  { value: 9, label: 'Приглашения', barColor: 'var(--ok)' },
];

// ─── MOCK-MOCK activity feed - replace with GET /api/v1/admin/users/{id}/activity ─
const MOCK_MOCK_activity: ActivityEntry[] = [
  { id: 'act-1', time: '09:14', text: 'Вход в систему · Chrome / macOS' },
  { id: 'act-2', time: '08:30', text: 'Запустил скоринг 24 вакансий' },
  { id: 'act-3', time: 'вчера', text: 'Автопилот отправил 12 откликов' },
  { id: 'act-4', time: 'вчера', text: 'Обновил резюме · версия 3' },
  { id: 'act-5', time: '17 июн', text: 'Подключил ключ OpenAI' },
];

// ─── Status display ───────────────────────────────────────────────────────────

function StatusBadge({ status }: { status: UserStatus }) {
  const tone = status === 'active' ? 'green' : status === 'blocked' ? 'red' : 'warn';
  return <Badge tone={tone} dot>{status}</Badge>;
}

// ─── Profile sidebar card ─────────────────────────────────────────────────────

function ProfileCard({
  user,
  onBlock,
}: {
  user: AdminUserDetail;
  onBlock: () => void;
}) {
  const statusClass =
    user.status === 'active'
      ? 'active'
      : user.status === 'blocked'
      ? 'blocked'
      : 'pending';

  return (
    <aside className="card u-card">
      <span
        className="av"
        style={{
          width: 72,
          height: 72,
          borderRadius: 20,
          fontSize: 24,
          background: 'var(--accent-soft)',
          color: 'var(--accent)',
          margin: '0 auto 14px',
        }}
      >
        {user.initials}
      </span>
      <div className="ue">{user.email}</div>
      <div className="ur">{user.displayName} · {user.role}</div>
      <span className={`u-status ${statusClass}`}>
        <span style={{ width: 7, height: 7, borderRadius: '50%', background: 'currentColor' }} />
        {user.status}
      </span>

      <div className="u-meta">
        <div className="r"><span className="k">ID</span><span className="v">{user.id}</span></div>
        <div className="r"><span className="k">Регистрация</span><span className="v">{user.registeredAt}</span></div>
        <div className="r"><span className="k">Последний вход</span><span className="v">{user.lastLogin}</span></div>
        <div className="r">
          <span className="k">Согласие</span>
          <span className="v" style={{ color: 'var(--ok)' }}>{user.consentVersion}</span>
        </div>
        <div className="r">
          <span className="k">Подключений</span>
          <span className="v">{user.credentialsCount} ключа</span>
        </div>
      </div>

      <div className="u-actions">
        {/* MOCK-MOCK: block wires to POST /api/v1/admin/users/{id}/block */}
        <Button variant="danger" onClick={onBlock}>
          <Lock size={15} />
          Заблокировать
        </Button>
        {/* MOCK-MOCK: reset wires to POST /api/v1/admin/users/{id}/reset-password */}
        <Button variant="ghost" size="sm">
          <Key size={13} />
          Сбросить пароль
        </Button>
      </div>
    </aside>
  );
}

// ─── KPI mini row ─────────────────────────────────────────────────────────────

function UserKpis({ kpis }: { kpis: UserKpi[] }) {
  return (
    <div className="u-kpis">
      {kpis.map((kpi) => (
        <div key={kpi.label} className="card u-kpi">
          <div className="v">{kpi.value}</div>
          <div className="l">{kpi.label}</div>
        </div>
      ))}
    </div>
  );
}

// ─── Mini funnel card ─────────────────────────────────────────────────────────

function MiniFunnelCard({ steps }: { steps: FunnelStep[] }) {
  return (
    <Card style={{ marginBottom: 18 }}>
      <CardHead
        title="Воронка пользователя"
        actions={<Badge tone="faint">глазами админа</Badge>}
      />
      <div className="mini-funnel">
        {steps.map((step) => (
          <div key={step.label} className="mf-step">
            <div className="mv">{step.value}</div>
            <div className="ml">{step.label}</div>
            <div
              className="mf-bar"
              style={{
                background: step.barColor,
                opacity: step.barOpacity ?? 1,
              }}
            />
          </div>
        ))}
      </div>
    </Card>
  );
}

// ─── Activity feed card ───────────────────────────────────────────────────────

function ActivityCard({ entries }: { entries: ActivityEntry[] }) {
  const [period, setPeriod] = useState('7');

  return (
    <Card>
      <CardHead
        title="Активность"
        actions={
          <Select
            style={{ width: 'auto' }}
            value={period}
            onChange={(e) => setPeriod(e.target.value)}
          >
            <option value="7">7 дней</option>
            <option value="30">30 дней</option>
          </Select>
        }
      />
      {/* MOCK-MOCK: activity entries from GET /api/v1/admin/users/{id}/activity?days={period} */}
      <div className="act-feed">
        {entries.map((entry) => (
          <div key={entry.id} className="af">
            <span className="at">{entry.time}</span>
            <div>{entry.text}</div>
          </div>
        ))}
      </div>
    </Card>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function AdminUserPage() {
  const { id } = useParams<{ id?: string }>();
  const [isBlocked, setIsBlocked] = useState(false);

  // MOCK-MOCK: user data from GET /api/v1/admin/users/{id}
  // Using fixed MOCK data; id param would be used to fetch real data
  const user: AdminUserDetail = {
    ...MOCK_MOCK_user,
    status: isBlocked ? 'blocked' : MOCK_MOCK_user.status,
  };

  // Suppress unused variable warning - id will be used when API is wired
  void id;

  function handleBlock() {
    // MOCK-MOCK: wires to POST /api/v1/admin/users/{id}/block
    setIsBlocked(true);
  }

  return (
    <>
      <div className="top" style={{ marginBottom: 0 }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 14 }}>
          <Link to="/admin/tables" className="back">
            <ArrowLeft size={14} />
            К таблице пользователей
          </Link>
        </div>
        <div className="tactions">
          <StatusBadge status={user.status} />
        </div>
      </div>

      {/* Hidden PageHeader for screen-reader crumb context */}
      <PageHeader crumb="Суперадмин" title={user.email} />

      <div className="u-layout">
        <ProfileCard user={user} onBlock={handleBlock} />

        <section>
          {/* MOCK-MOCK: kpi values from GET /api/v1/admin/users/{id}/kpis */}
          <UserKpis kpis={MOCK_MOCK_kpis} />

          {/* MOCK-MOCK: funnel steps from GET /api/v1/admin/users/{id}/funnel */}
          <MiniFunnelCard steps={MOCK_MOCK_funnel} />

          {/* MOCK-MOCK: activity entries from GET /api/v1/admin/users/{id}/activity */}
          <ActivityCard entries={MOCK_MOCK_activity} />
        </section>
      </div>
    </>
  );
}
