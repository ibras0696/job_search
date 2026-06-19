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
import { Card } from '@/components/ui';

// ─── AdminTablesPage - 1:1 with design/app/admin-tables.html ─────────────────
// All table data is MOCK-MOCK (TZ §23) until GET /api/v1/admin/tables/* lands.

// ─── Types ────────────────────────────────────────────────────────────────────

type EntityType = 'users' | 'applications' | 'vacancies' | 'credentials' | 'auditlog';
type UserRole = 'seeker' | 'superadmin';
type UserStatus = 'active' | 'pending' | 'blocked';

interface UserRow {
  id: string;
  initials: string;
  avatarBg: string;
  avatarColor: string;
  email: string;
  role: UserRole;
  status: UserStatus;
  applications: number | null;
  lastLogin: string;
  registeredAt: string;
}

// ─── MOCK-MOCK dataset - replace with GET /api/v1/admin/tables/users ──────────
const MOCK_MOCK_users: UserRow[] = [
  {
    id: 'u1',
    initials: 'ИА',
    avatarBg: 'var(--accent-soft)',
    avatarColor: 'var(--accent)',
    email: 'davea5201@zohomail.com',
    role: 'seeker',
    status: 'active',
    applications: 142,
    lastLogin: 'сегодня 09:14',
    registeredAt: '12.04.2026',
  },
  {
    id: 'u2',
    initials: 'ам',
    avatarBg: 'var(--accent-soft)',
    avatarColor: 'var(--accent)',
    email: 'a.morozov@gmail.com',
    role: 'seeker',
    status: 'pending',
    applications: 0,
    lastLogin: '-',
    registeredAt: '19.06.2026',
  },
  {
    id: 'u3',
    initials: 'SA',
    avatarBg: 'var(--warn-soft)',
    avatarColor: 'var(--warn)',
    email: 'root@jobpilot.io',
    role: 'superadmin',
    status: 'active',
    applications: null,
    lastLogin: 'сегодня 08:00',
    registeredAt: '01.01.2026',
  },
  {
    id: 'u4',
    initials: 'tt',
    avatarBg: 'var(--danger-soft)',
    avatarColor: 'var(--danger)',
    email: 'test12834@tempmail.io',
    role: 'seeker',
    status: 'blocked',
    applications: 3,
    lastLogin: '15.06.2026',
    registeredAt: '14.06.2026',
  },
  {
    id: 'u5',
    initials: 'ек',
    avatarBg: 'var(--accent-soft)',
    avatarColor: 'var(--accent)',
    email: 'e.kuznetsova@yandex.ru',
    role: 'seeker',
    status: 'active',
    applications: 67,
    lastLogin: 'вчера 21:30',
    registeredAt: '02.05.2026',
  },
  {
    id: 'u6',
    initials: 'ди',
    avatarBg: 'var(--accent-soft)',
    avatarColor: 'var(--accent)',
    email: 'd.ivanov@mail.ru',
    role: 'seeker',
    status: 'active',
    applications: 211,
    lastLogin: 'сегодня 07:02',
    registeredAt: '18.03.2026',
  },
];

// ─── Entity tab definitions ───────────────────────────────────────────────────

interface EntityTab {
  id: EntityType;
  label: string;
  count: string;
  icon: React.ReactNode;
}

// MOCK-MOCK: entity counts from GET /api/v1/admin/tables/counts
const MOCK_MOCK_entity_tabs: EntityTab[] = [
  { id: 'users', label: 'Users', count: '1 284', icon: <Users size={15} /> },
  { id: 'applications', label: 'Applications', count: '18.2k', icon: <Lightning size={15} /> },
  { id: 'vacancies', label: 'Vacancies', count: '42.7k', icon: <MagnifyingGlass size={15} /> },
  { id: 'credentials', label: 'Credentials', count: '2 940', icon: <Lock size={15} /> },
  { id: 'auditlog', label: 'AuditLog', count: '94.1k', icon: <FileText size={15} /> },
];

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

// ─── Users table ──────────────────────────────────────────────────────────────

function UsersTable({
  rows,
  searchQuery,
  statusFilter,
  roleFilter,
}: {
  rows: UserRow[];
  searchQuery: string;
  statusFilter: string;
  roleFilter: string;
}) {
  const filtered = rows.filter((r) => {
    const matchSearch = r.email.toLowerCase().includes(searchQuery.toLowerCase());
    const matchStatus = statusFilter === 'all' || r.status === statusFilter;
    const matchRole = roleFilter === 'all' || r.role === roleFilter;
    return matchSearch && matchStatus && matchRole;
  });

  return (
    <Card>
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Email</th>
              <th>Роль</th>
              <th>Статус</th>
              <th>Откликов</th>
              <th>Последний вход</th>
              <th>Регистрация</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((row) => (
              <tr key={row.id}>
                <td>
                  <div className="cell-company">
                    <span
                      className="logo-sq"
                      style={{
                        background: row.avatarBg,
                        color: row.avatarColor,
                      }}
                    >
                      {row.initials}
                    </span>
                    {row.email}
                  </div>
                </td>
                <td><RolePill role={row.role} /></td>
                <td><StatusCell status={row.status} /></td>
                <td className="mono">
                  {row.applications === null ? (
                    <span style={{ color: 'var(--faint)' }}>-</span>
                  ) : (
                    row.applications
                  )}
                </td>
                <td className="mono" style={{ color: row.lastLogin === '-' ? 'var(--faint)' : 'var(--muted)' }}>
                  {row.lastLogin}
                </td>
                <td className="mono" style={{ color: 'var(--muted)' }}>{row.registeredAt}</td>
                <td>
                  <Link to={`/admin/users/${row.id}`} className="rowmenu" aria-label="Открыть пользователя">
                    <ArrowRight size={15} />
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {/* MOCK-MOCK: pagination wires to GET /api/v1/admin/tables/users?page=N */}
      <div className="tfoot">
        <span data-mock="MOCK-MOCK">Показано 1-{filtered.length} из 1 284</span>
        <div className="pager">
          <button aria-label="Назад">&#8249;</button>
          <button className="on">1</button>
          <button>2</button>
          <button>3</button>
          <button>...</button>
          <button>214</button>
          <button aria-label="Вперёд">&#8250;</button>
        </div>
      </div>
    </Card>
  );
}

// ─── Placeholder for non-Users entities ──────────────────────────────────────

function EntityPlaceholder({ entity }: { entity: EntityType }) {
  const labels: Record<EntityType, string> = {
    users: 'Users',
    applications: 'Applications',
    vacancies: 'Vacancies',
    credentials: 'Credentials',
    auditlog: 'AuditLog',
  };

  return (
    <Card>
      {/* MOCK-MOCK: replace with GET /api/v1/admin/tables/{entity} */}
      <div className="empty">
        <div className="empty-icon">
          <Briefcase size={26} color="var(--faint)" />
        </div>
        <h4>{labels[entity]}</h4>
        <p data-mock="MOCK-MOCK">Данные MOCK - таблица {labels[entity]} появится при подключении GET /api/v1/admin/tables/{entity}</p>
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

  return (
    <>
      <PageHeader
        crumb="Данные"
        title="Таблицы данных"
        // MOCK-MOCK: "только чтение" note is informational, not from API
        sub="только чтение · правка чужих секретов запрещена"
      />

      {/* Entity switcher */}
      <div className="entity-tabs">
        {MOCK_MOCK_entity_tabs.map((et) => (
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

      {/* Toolbar - only shown for Users since others are placeholders */}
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

      {/* Content area */}
      {activeEntity === 'users' ? (
        <UsersTable
          rows={MOCK_MOCK_users}
          searchQuery={searchQuery}
          statusFilter={statusFilter}
          roleFilter={roleFilter}
        />
      ) : (
        <EntityPlaceholder entity={activeEntity} />
      )}
    </>
  );
}
