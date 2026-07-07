import { useParams, Link } from 'react-router-dom';
import {
  ArrowLeft,
  Lock,
  LockOpen,
  CheckCircle,
  Spinner,
  Users,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Card, Skeleton } from '@/components/ui';
import {
  useSuperadminUsers,
  useApproveUser,
  useBlockUser,
  useUnblockUser,
  useAdminUserAnalytics,
} from '@/lib/hooks/useSuperadmin';
import type { SuperadminUser } from '@/lib/api/superadmin';
import { useState } from 'react';

// ─── AdminUserPage - wired to GET /superadmin/users ──────────────────────────
// With :id -> find user in list and show detail + approve/block/unblock actions.
// Without :id -> show full user list (same data source).
// Per-user KPIs and funnel from GET /superadmin/users/{id}/analytics.

// ─── Status badge ────────────────────────────────────────────────────────────

function StatusBadge({ status }: { status: SuperadminUser['status'] }) {
  const tone = status === 'active' ? 'green' : status === 'blocked' ? 'red' : 'warn';
  return <Badge tone={tone} dot>{status}</Badge>;
}

// ─── Initials helper ──────────────────────────────────────────────────────────

function getInitials(user: SuperadminUser): string {
  if (user.display_name) {
    return user.display_name
      .split(' ')
      .map((p) => p[0] ?? '')
      .join('')
      .slice(0, 2)
      .toUpperCase();
  }
  return user.email.slice(0, 2).toUpperCase();
}

// ─── Profile card sidebar ─────────────────────────────────────────────────────

function ProfileCard({
  user,
  onApprove,
  onBlock,
  onUnblock,
  busy,
}: {
  user: SuperadminUser;
  onApprove: () => void;
  onBlock: () => void;
  onUnblock: () => void;
  busy: boolean;
}) {
  const registeredAt = new Date(user.created_at).toLocaleDateString('ru-RU');
  const lastLogin = user.last_login_at
    ? new Date(user.last_login_at).toLocaleDateString('ru-RU')
    : '-';
  const initials = getInitials(user);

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
        {initials}
      </span>
      <div className="ue">{user.email}</div>
      <div className="ur">{user.display_name ?? user.email} - {user.role}</div>
      <div style={{ marginTop: 8 }}>
        <StatusBadge status={user.status} />
      </div>

      <div className="u-meta">
        <div className="r"><span className="k">ID</span><span className="v mono">{user.id.slice(0, 12)}...</span></div>
        <div className="r"><span className="k">Регистрация</span><span className="v">{registeredAt}</span></div>
        <div className="r"><span className="k">Последний вход</span><span className="v">{lastLogin}</span></div>
        <div className="r"><span className="k">Роль</span><span className="v">{user.role}</span></div>
      </div>

      <div className="u-actions">
        {user.status === 'pending' && (
          <Button variant="ok" onClick={onApprove} disabled={busy}>
            {busy ? <Spinner size={15} /> : <CheckCircle size={15} />}
            Одобрить
          </Button>
        )}
        {user.status !== 'blocked' && (
          <Button variant="danger" onClick={onBlock} disabled={busy}>
            {busy ? <Spinner size={15} /> : <Lock size={15} />}
            Заблокировать
          </Button>
        )}
        {user.status === 'blocked' && (
          <Button variant="ghost" onClick={onUnblock} disabled={busy}>
            {busy ? <Spinner size={15} /> : <LockOpen size={15} />}
            Разблокировать
          </Button>
        )}
      </div>
    </aside>
  );
}

// ─── KPI row + stage breakdown (GET /superadmin/users/{id}/analytics) ────────

function UserAnalyticsSection({ userId }: { userId: string }) {
  const { data: envelope, isLoading, isError } = useAdminUserAnalytics(userId);
  const analytics = envelope?.data;

  if (isLoading) {
    return (
      <>
        <div className="u-kpis">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="card u-kpi">
              <Skeleton height={28} width="60%" style={{ margin: '0 auto 6px' }} />
              <Skeleton height={12} width="50%" style={{ margin: '0 auto' }} />
            </div>
          ))}
        </div>
        <Card style={{ marginBottom: 18 }}>
          <div className="adm-card-core">
            <Skeleton height={70} />
          </div>
        </Card>
      </>
    );
  }

  if (isError || !analytics) {
    return (
      <Card style={{ marginBottom: 18 }}>
        <div className="adm-card-core" style={{ color: 'var(--muted)', fontSize: 13 }}>
          {isError ? 'Ошибка загрузки статистики пользователя' : 'Нет данных'}
        </div>
      </Card>
    );
  }

  const stageEntries = Object.entries(analytics.by_stage).sort((a, b) => b[1] - a[1]);
  const topStages = stageEntries.slice(0, 2);

  const kpis = [
    { value: String(analytics.sent_total), label: 'Откликов всего' },
    { value: `${Math.round(analytics.reply_rate * 100)}%`, label: 'Ответов' },
    ...(topStages[0] ? [{ value: String(topStages[0][1]), label: topStages[0][0] }] : []),
    ...(topStages[1] ? [{ value: String(topStages[1][1]), label: topStages[1][0] }] : []),
  ];

  return (
    <>
      <div className="u-kpis">
        {kpis.map((kpi) => (
          <div key={kpi.label} className="card u-kpi">
            <div className="v">{kpi.value}</div>
            <div className="l">{kpi.label}</div>
          </div>
        ))}
      </div>

      {stageEntries.length > 0 && (
        <Card style={{ marginBottom: 18 }}>
          <div className="adm-card-core">
            <h2 className="adm-card-h">Воронка по стадиям</h2>
            <div className="adm-card-sub">количество заявок на каждой стадии</div>
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Стадия</th>
                    <th>Кол-во</th>
                  </tr>
                </thead>
                <tbody>
                  {stageEntries.map(([stage, count]) => (
                    <tr key={stage}>
                      <td>{stage}</td>
                      <td className="mono">{count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </Card>
      )}
    </>
  );
}

// ─── Detail view for a single user ───────────────────────────────────────────

function UserDetail({ user }: { user: SuperadminUser }) {
  const [busy, setBusy] = useState(false);
  const approveUser = useApproveUser();
  const blockUser = useBlockUser();
  const unblockUser = useUnblockUser();

  function handleApprove() {
    setBusy(true);
    approveUser.mutate(user.id, { onSettled: () => setBusy(false) });
  }

  function handleBlock() {
    setBusy(true);
    blockUser.mutate({ id: user.id }, { onSettled: () => setBusy(false) });
  }

  function handleUnblock() {
    setBusy(true);
    unblockUser.mutate(user.id, { onSettled: () => setBusy(false) });
  }

  return (
    <>
      <div className="top" style={{ marginBottom: 0 }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 14 }}>
          <Link to="/admin/users" className="back">
            <ArrowLeft size={14} />
            К списку пользователей
          </Link>
        </div>
        <div className="tactions">
          <StatusBadge status={user.status} />
        </div>
      </div>

      <PageHeader crumb="Суперадмин" title={user.email} />

      <div className="u-layout">
        <ProfileCard
          user={user}
          onApprove={handleApprove}
          onBlock={handleBlock}
          onUnblock={handleUnblock}
          busy={busy}
        />

        <section>
          <UserAnalyticsSection userId={user.id} />
        </section>
      </div>
    </>
  );
}

// ─── List view when no :id ────────────────────────────────────────────────────

function UserList({ users }: { users: SuperadminUser[] }) {
  if (users.length === 0) {
    return (
      <Card style={{ padding: '60px 24px', textAlign: 'center', color: 'var(--muted)' }}>
        <Users size={40} color="var(--faint)" style={{ marginBottom: 12 }} />
        <p>Нет пользователей</p>
      </Card>
    );
  }

  return (
    <Card>
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Email</th>
              <th>Имя</th>
              <th>Роль</th>
              <th>Статус</th>
              <th>Регистрация</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => {
              const registeredAt = new Date(u.created_at).toLocaleDateString('ru-RU');
              return (
                <tr key={u.id}>
                  <td>{u.email}</td>
                  <td>{u.display_name ?? '-'}</td>
                  <td className="mono" style={{ color: 'var(--muted)' }}>{u.role}</td>
                  <td>
                    <Badge tone={u.status === 'active' ? 'green' : u.status === 'pending' ? 'warn' : 'red'}>
                      {u.status}
                    </Badge>
                  </td>
                  <td className="mono" style={{ color: 'var(--muted)' }}>{registeredAt}</td>
                  <td>
                    <Link to={`/admin/users/${u.id}`} className="rowmenu" aria-label="Открыть пользователя">
                      <ArrowLeft size={15} style={{ transform: 'rotate(180deg)' }} />
                    </Link>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function AdminUserPage() {
  const { id } = useParams<{ id?: string }>();
  const { data: envelope, isLoading, isError } = useSuperadminUsers({ limit: 200 });
  const allUsers = envelope?.data?.items ?? [];
  const targetUser = id ? allUsers.find((u) => u.id === id) ?? null : null;

  if (isLoading) {
    return (
      <>
        <PageHeader crumb="Суперадмин" title="Пользователь" />
        <div style={{ padding: '40px 0' }}>
          <Skeleton height={20} width="30%" style={{ marginBottom: 16 }} />
          <Skeleton height={14} width="60%" style={{ marginBottom: 10 }} />
          <Skeleton height={14} width="50%" />
        </div>
      </>
    );
  }

  if (isError) {
    return (
      <>
        <PageHeader crumb="Суперадмин" title="Ошибка" />
        <Card style={{ padding: '40px 24px', textAlign: 'center', color: 'var(--danger)' }}>
          <p>Ошибка загрузки данных</p>
        </Card>
      </>
    );
  }

  // Detail view
  if (id) {
    if (!targetUser) {
      return (
        <>
          <div className="top" style={{ marginBottom: 0 }}>
            <Link to="/admin/users" className="back">
              <ArrowLeft size={14} />
              К списку пользователей
            </Link>
          </div>
          <PageHeader crumb="Суперадмин" title="Пользователь не найден" />
          <Card style={{ padding: '40px 24px', textAlign: 'center', color: 'var(--muted)' }}>
            <p>Пользователь с ID {id} не найден</p>
          </Card>
        </>
      );
    }
    return <UserDetail user={targetUser} />;
  }

  // List view
  return (
    <>
      <PageHeader
        crumb="Суперадмин"
        title="Пользователи"
        sub={`${allUsers.length} пользователей`}
      />
      <UserList users={allUsers} />
    </>
  );
}
