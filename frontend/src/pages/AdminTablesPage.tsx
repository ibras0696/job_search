import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Briefcase,
  FileText,
  Lightning,
  Lock,
  MagnifyingGlass,
  Users,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Card } from '@/components/ui';
import { useSuperadminUsers, useSuperadminOverview } from '@/lib/hooks/useSuperadmin';
import type { SuperadminUser } from '@/lib/api/superadmin';

// ─── AdminTablesPage ──────────────────────────────────────────────────────────
// MOCK-MOCK (full page, partial real): No generic /admin/tables/* endpoint exists
// (API_CONTRACT.md "No endpoint exists"). The Users tab is wired to the real
// GET /superadmin/users. All other entity tabs (applications, vacancies,
// credentials, auditlog) show placeholders - no browseable table endpoint exists.

// ─── Types ────────────────────────────────────────────────────────────────────

type EntityType = 'users' | 'applications' | 'vacancies' | 'credentials' | 'auditlog';
type UserRole = 'seeker' | 'superadmin';
type UserStatus = 'active' | 'pending' | 'blocked';

// ─── Entity tab definitions ───────────────────────────────────────────────────

interface EntityTab {
  id: EntityType;
  label: string;
  count: string;
  icon: React.ReactNode;
}

// ─── Status cell ──────────────────────────────────────────────────────────────

function StatusCell({ status }: { status: UserStatus }) {
  const cls =
    status === 'active'
      ? 'st-active'
      : status === 'pending'
      ? 'st-pending'
      : 'st-blocked';
  return <span className={`mono ${cls}`}>● {status}</span>;
}

// ─── Role pill ────────────────────────────────────────────────────────────────

function RolePill({ role }: { role: UserRole }) {
  return (
    <span className={`role-pill ${role === 'superadmin' ? 'rp-admin' : 'rp-seeker'}`}>
      {role}
    </span>
  );
}

// ─── Users table (real data from GET /superadmin/users) ──────────────────────

function UsersTable({
  rows,
  searchQuery,
  statusFilter,
  roleFilter,
}: {
  rows: SuperadminUser[];
  searchQuery: string;
  statusFilter: string;
  roleFilter: string;
}) {
  const filtered = rows.filter((r) => {
    const matchSearch = r.email.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (r.display_name ?? '').toLowerCase().includes(searchQuery.toLowerCase());
    const matchStatus = statusFilter === 'all' || r.status === statusFilter;
    const matchRole = roleFilter === 'all' || r.role === roleFilter;
    return matchSearch && matchStatus && matchRole;
  });

  if (filtered.length === 0) {
    return (
      <Card>
        <div className="empty">
          <div className="empty-icon">
            <Users size={26} color="var(--faint)" />
          </div>
          <h4>Нет пользователей</h4>
          <p style={{ color: 'var(--muted)', fontSize: 13 }}>
            {rows.length > 0 ? 'Нет результатов по фильтру' : 'Пользователи ещё не зарегистрированы'}
          </p>
        </div>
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
              <th>Последний вход</th>
              <th>Регистрация</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((row) => {
              const registeredAt = new Date(row.created_at).toLocaleDateString('ru-RU');
              const lastLogin = row.last_login_at
                ? new Date(row.last_login_at).toLocaleDateString('ru-RU')
                : '-';
              const initials = row.display_name
                ? row.display_name.split(' ').map((p) => p[0] ?? '').join('').slice(0, 2).toUpperCase()
                : row.email.slice(0, 2).toUpperCase();

              return (
                <tr key={row.id}>
                  <td>
                    <div className="cell-company">
                      <span
                        className="logo-sq"
                        style={{
                          background: row.status === 'blocked' ? 'var(--danger-soft)' : 'var(--accent-soft)',
                          color: row.status === 'blocked' ? 'var(--danger)' : 'var(--accent)',
                        }}
                      >
                        {initials}
                      </span>
                      {row.email}
                    </div>
                  </td>
                  <td>{row.display_name ?? '-'}</td>
                  <td><RolePill role={row.role as UserRole} /></td>
                  <td><StatusCell status={row.status} /></td>
                  <td className="mono" style={{ color: lastLogin === '-' ? 'var(--faint)' : 'var(--muted)' }}>
                    {lastLogin}
                  </td>
                  <td className="mono" style={{ color: 'var(--muted)' }}>{registeredAt}</td>
                  <td>
                    <Link to={`/admin/users/${row.id}`} className="rowmenu" aria-label="Открыть пользователя">
                      <ArrowRight size={15} />
                    </Link>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="tfoot">
        <span>Показано {filtered.length} из {rows.length}</span>
      </div>
    </Card>
  );
}

// ─── Placeholder for non-Users entities (MOCK-MOCK: no endpoint) ──────────────

function EntityPlaceholder({ entity }: { entity: EntityType }) {
  const labels: Record<EntityType, string> = {
    users: 'Users',
    applications: 'Applications',
    vacancies: 'Vacancies',
    credentials: 'Credentials',
    auditlog: 'AuditLog',
  };

  return (
    // MOCK-MOCK: no /admin/tables/{entity} endpoint exists (API_CONTRACT.md)
    <Card data-mock="MOCK-MOCK">
      <div className="empty">
        <div className="empty-icon">
          <Briefcase size={26} color="var(--faint)" />
        </div>
        <h4>{labels[entity]}</h4>
        <p style={{ color: 'var(--muted)', fontSize: 13 }}>
          Нет endpoint для просмотра таблицы {labels[entity]} (API_CONTRACT.md)
        </p>
      </div>
    </Card>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function AdminTablesPage() {
  const [activeEntity, setActiveEntity] = useState<EntityType>('users');
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [roleFilter, setRoleFilter] = useState('all');

  const { data: usersEnvelope, isLoading: usersLoading } = useSuperadminUsers({ limit: 200 });
  const { data: overviewEnvelope } = useSuperadminOverview();
  const users = usersEnvelope?.data?.items ?? [];
  const totalUsers = overviewEnvelope?.data?.total_users ?? users.length;
  const totalApps = overviewEnvelope?.data?.total_applications;

  // MOCK-MOCK: entity counts for non-user entities - no endpoint exists (API_CONTRACT.md)
  const entityTabs: EntityTab[] = [
    { id: 'users', label: 'Users', count: String(totalUsers), icon: <Users size={15} /> },
    // MOCK-MOCK counts below: no /superadmin/tables/counts endpoint
    { id: 'applications', label: 'Applications', count: totalApps != null ? String(totalApps) : '-', icon: <Lightning size={15} /> },
    { id: 'vacancies', label: 'Vacancies', count: '-', icon: <MagnifyingGlass size={15} /> },
    { id: 'credentials', label: 'Credentials', count: '-', icon: <Lock size={15} /> },
    { id: 'auditlog', label: 'AuditLog', count: '-', icon: <FileText size={15} /> },
  ];

  return (
    <>
      <PageHeader
        crumb="Данные"
        title="Таблицы данных"
        sub="только чтение - правка чужих секретов запрещена"
      />

      {/* Entity switcher */}
      <div className="entity-tabs">
        {entityTabs.map((et) => (
          <button
            key={et.id}
            className={`etab${activeEntity === et.id ? ' act' : ''}`}
            onClick={() => setActiveEntity(et.id)}
          >
            {et.icon}
            {et.label}
            <span className="ec">{et.count}</span>
          </button>
        ))}
      </div>

      {/* Toolbar - only shown for Users */}
      {activeEntity === 'users' && (
        <div className="table-toolbar">
          <div className="input-icon-wrap">
            <svg className="input-icon" viewBox="0 0 24 24" fill="none" stroke="var(--faint)" strokeWidth="1.8" strokeLinecap="round">
              <circle cx="11" cy="11" r="7" /><path d="M16 16l5 5" />
            </svg>
            <input
              className="input"
              placeholder="Поиск по email..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>
          <select
            className="input"
            style={{ width: 'auto' }}
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="all">Все статусы</option>
            <option value="active">active</option>
            <option value="pending">pending</option>
            <option value="blocked">blocked</option>
          </select>
          <select
            className="input"
            style={{ width: 'auto' }}
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
          >
            <option value="all">Все роли</option>
            <option value="seeker">seeker</option>
            <option value="superadmin">superadmin</option>
          </select>
          <span className="readonly-note">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
              <rect x="3" y="11" width="18" height="10" rx="2" />
              <path d="M7 11V8a5 5 0 0 1 10 0v3" />
            </svg>
            read-only
          </span>
        </div>
      )}

      {/* Users loading state */}
      {activeEntity === 'users' && usersLoading && (
        <Badge tone="faint">Загрузка...</Badge>
      )}

      {/* Content area */}
      {activeEntity === 'users' && !usersLoading ? (
        <UsersTable
          rows={users}
          searchQuery={searchQuery}
          statusFilter={statusFilter}
          roleFilter={roleFilter}
        />
      ) : activeEntity !== 'users' ? (
        <EntityPlaceholder entity={activeEntity} />
      ) : null}
    </>
  );
}
