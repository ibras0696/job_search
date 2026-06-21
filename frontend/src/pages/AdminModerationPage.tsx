import {
  CheckCircle,
  ShieldCheck,
  Spinner,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Card, Tabs } from '@/components/ui';
import {
  useSuperadminUsers,
  useApproveUser,
  useBlockUser,
  useUnblockUser,
} from '@/lib/hooks/useSuperadmin';
import type { SuperadminUser } from '@/lib/api/superadmin';
import { useState } from 'react';

// ─── AdminModerationPage - wired to GET /superadmin/users ────────────────────
// Pending tab: filter status == 'pending' -> approve/block actions.
// Active/Blocked tabs: filter by respective status.
// All actions wired to POST /superadmin/users/{id}/approve|block|unblock.

// ─── Tab definitions ──────────────────────────────────────────────────────────

type TabId = 'pending' | 'active' | 'blocked';

const TAB_ITEMS = [
  { id: 'pending', label: 'Ожидают' },
  { id: 'active', label: 'Активные' },
  { id: 'blocked', label: 'Заблокированные' },
];

// ─── Icon helpers ─────────────────────────────────────────────────────────────

function IconX() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" style={{ width: 14, height: 14 }}>
      <path d="M18 6 6 18M6 6l12 12" />
    </svg>
  );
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

// ─── Pending user card ────────────────────────────────────────────────────────

function PendingCard({
  user,
  onApprove,
  onBlock,
  approving,
  blocking,
}: {
  user: SuperadminUser;
  onApprove: (id: string) => void;
  onBlock: (id: string) => void;
  approving: boolean;
  blocking: boolean;
}) {
  const initials = getInitials(user);
  const date = new Date(user.created_at).toLocaleDateString('ru-RU', {
    day: 'numeric',
    month: 'long',
    hour: '2-digit',
    minute: '2-digit',
  });

  return (
    <Card className="mod">
      <span className="av" style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}>
        {initials}
      </span>

      <div className="info">
        <div className="em">{user.email}</div>
        <div className="mt">
          <span>ID: {user.id.slice(0, 8)}</span>
          <span>{date}</span>
          <span style={{ color: 'var(--muted)' }}>роль: {user.role}</span>
        </div>
      </div>

      <div className="mod-actions">
        <Button variant="ok" size="sm" onClick={() => onApprove(user.id)} disabled={approving || blocking}>
          {approving ? <Spinner size={14} className="spin" /> : <CheckCircle weight="bold" size={14} />}
          Одобрить
        </Button>
        <Button variant="danger" size="sm" onClick={() => onBlock(user.id)} disabled={approving || blocking}>
          {blocking ? <Spinner size={14} className="spin" /> : <IconX />}
          Заблокировать
        </Button>
      </div>
    </Card>
  );
}

// ─── Active user card ─────────────────────────────────────────────────────────

function ActiveCard({
  user,
  onBlock,
  blocking,
}: {
  user: SuperadminUser;
  onBlock: (id: string) => void;
  blocking: boolean;
}) {
  const initials = getInitials(user);
  const lastLogin = user.last_login_at
    ? new Date(user.last_login_at).toLocaleDateString('ru-RU')
    : '-';

  return (
    <Card className="mod">
      <span className="av" style={{ background: 'var(--accent-soft)', color: 'var(--accent)' }}>
        {initials}
      </span>
      <div className="info">
        <div className="em">
          {user.email}
          <Badge tone="green" dot>active</Badge>
        </div>
        <div className="mt">
          <span>ID: {user.id.slice(0, 8)}</span>
          <span>последний вход: {lastLogin}</span>
          <span style={{ color: 'var(--muted)' }}>роль: {user.role}</span>
        </div>
      </div>
      <div className="mod-actions">
        <Button variant="danger" size="sm" onClick={() => onBlock(user.id)} disabled={blocking}>
          {blocking ? <Spinner size={14} className="spin" /> : <IconX />}
          Заблокировать
        </Button>
      </div>
    </Card>
  );
}

// ─── Blocked user card ────────────────────────────────────────────────────────

function BlockedCard({
  user,
  onUnblock,
  unblocking,
}: {
  user: SuperadminUser;
  onUnblock: (id: string) => void;
  unblocking: boolean;
}) {
  const initials = getInitials(user);

  return (
    <Card className="mod">
      <span className="av" style={{ background: 'var(--danger-soft)', color: 'var(--danger)' }}>
        {initials}
      </span>
      <div className="info">
        <div className="em">
          {user.email}
          <Badge tone="red" dot>blocked</Badge>
        </div>
        <div className="mt">
          <span>ID: {user.id.slice(0, 8)}</span>
          <span style={{ color: 'var(--muted)' }}>роль: {user.role}</span>
        </div>
      </div>
      <div className="mod-actions">
        <Button variant="ghost" size="sm" onClick={() => onUnblock(user.id)} disabled={unblocking}>
          {unblocking ? <Spinner size={14} className="spin" /> : null}
          Разблокировать
        </Button>
      </div>
    </Card>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function AdminModerationPage() {
  const [activeTab, setActiveTab] = useState<TabId>('pending');

  const { data: envelope, isLoading, isError } = useSuperadminUsers({ limit: 200 });
  const allUsers = envelope?.data?.items ?? [];

  const pendingUsers = allUsers.filter((u) => u.status === 'pending');
  const activeUsers = allUsers.filter((u) => u.status === 'active');
  const blockedUsers = allUsers.filter((u) => u.status === 'blocked');

  // Track per-user optimistic mutation state
  const [actingId, setActingId] = useState<string | null>(null);
  const [actingKind, setActingKind] = useState<'approve' | 'block' | 'unblock' | null>(null);

  const approveUser = useApproveUser();
  const blockUser = useBlockUser();
  const unblockUser = useUnblockUser();

  function handleApprove(id: string) {
    setActingId(id);
    setActingKind('approve');
    approveUser.mutate(id, {
      onSettled: () => { setActingId(null); setActingKind(null); },
    });
  }

  function handleBlock(id: string) {
    setActingId(id);
    setActingKind('block');
    blockUser.mutate({ id }, {
      onSettled: () => { setActingId(null); setActingKind(null); },
    });
  }

  function handleUnblock(id: string) {
    setActingId(id);
    setActingKind('unblock');
    unblockUser.mutate(id, {
      onSettled: () => { setActingId(null); setActingKind(null); },
    });
  }

  const tabItems = TAB_ITEMS.map((t) => {
    if (t.id === 'pending' && pendingUsers.length > 0) {
      return { ...t, label: `${t.label} (${pendingUsers.length})` };
    }
    return t;
  });

  const pendingCount = pendingUsers.length;

  return (
    <>
      <PageHeader
        crumb="Управление"
        title="Модерация регистраций"
        sub={
          isLoading
            ? 'Загрузка...'
            : isError
            ? 'Ошибка загрузки'
            : `${pendingCount} заявок ждут решения`
        }
        actions={
          <div className="tactions">
            <Tabs
              items={tabItems}
              active={activeTab}
              onChange={(v) => setActiveTab(v as TabId)}
            />
          </div>
        }
      />

      <div className="mod-wrap">
        {isLoading && (
          <Card style={{ padding: '40px 24px', textAlign: 'center', color: 'var(--muted)' }}>
            <Spinner size={24} style={{ marginBottom: 12 }} />
            <p>Загрузка...</p>
          </Card>
        )}

        {isError && (
          <Card style={{ padding: '40px 24px', textAlign: 'center', color: 'var(--danger)' }}>
            <p>Ошибка загрузки данных</p>
          </Card>
        )}

        {!isLoading && !isError && activeTab === 'pending' && (
          <>
            {pendingUsers.length === 0 ? (
              <Card className="card-body" style={{ padding: '60px 24px', textAlign: 'center', color: 'var(--muted)' }}>
                <ShieldCheck size={40} color="var(--ok)" style={{ marginBottom: 12 }} />
                <p>Все заявки обработаны</p>
              </Card>
            ) : (
              pendingUsers.map((user) => (
                <PendingCard
                  key={user.id}
                  user={user}
                  onApprove={handleApprove}
                  onBlock={handleBlock}
                  approving={actingId === user.id && actingKind === 'approve'}
                  blocking={actingId === user.id && actingKind === 'block'}
                />
              ))
            )}
          </>
        )}

        {!isLoading && !isError && activeTab === 'active' && (
          <>
            {activeUsers.length === 0 ? (
              <Card>
                <div className="empty">
                  <p>Нет активных пользователей</p>
                </div>
              </Card>
            ) : (
              activeUsers.map((user) => (
                <ActiveCard
                  key={user.id}
                  user={user}
                  onBlock={handleBlock}
                  blocking={actingId === user.id && actingKind === 'block'}
                />
              ))
            )}
          </>
        )}

        {!isLoading && !isError && activeTab === 'blocked' && (
          <>
            {blockedUsers.length === 0 ? (
              <Card>
                <div className="empty">
                  <p>Заблокированных нет</p>
                </div>
              </Card>
            ) : (
              blockedUsers.map((user) => (
                <BlockedCard
                  key={user.id}
                  user={user}
                  onUnblock={handleUnblock}
                  unblocking={actingId === user.id && actingKind === 'unblock'}
                />
              ))
            )}
          </>
        )}
      </div>
    </>
  );
}
