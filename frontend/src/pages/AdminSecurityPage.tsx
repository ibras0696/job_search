import { useState } from 'react';
import {
  Desktop,
  DeviceMobile,
  DownloadSimple,
  MapPin,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Card, CardHead } from '@/components/ui';

// ─── AdminSecurityPage - 1:1 with design/app/admin-security.html ─────────────
// All audit/security data is MOCK-MOCK (TZ §23) until endpoints land.

// ─── Types ────────────────────────────────────────────────────────────────────

type AuditTagKind = 'default' | 'ok' | 'warn' | 'danger';

interface AuditEntry {
  id: string;
  time: string;
  actor: string;
  action: string;
  tagKind: AuditTagKind;
  target: string;
  ip: string;
  corrId: string;
}

type LoginDevice = 'desktop' | 'mobile';

interface LoginEntry {
  id: string;
  email: string;
  device: LoginDevice;
  browser: string;
  os: string;
  location: string;
  time: string;
}

interface SuspiciousEntry {
  id: string;
  title: string;
  detail: string;
  kind: 'brute' | 'geo';
}

interface BlacklistEntry {
  id: string;
  initials: string;
  email: string;
  note: string;
}

// ─── MOCK-MOCK audit log - replace with GET /api/v1/admin/audit-log ───────────
const MOCK_MOCK_audit: AuditEntry[] = [
  { id: 'a1', time: '09:14:02', actor: 'davea5201', action: 'auth.login', tagKind: 'ok', target: 'User:ИА', ip: '91.108.x.x', corrId: 'a4f9...21' },
  { id: 'a2', time: '08:52:11', actor: 'root', action: 'user.block', tagKind: 'warn', target: 'User:tt', ip: '10.0.x.x', corrId: 'b711...04' },
  { id: 'a3', time: '08:30:44', actor: 'davea5201', action: 'ai.score_batch', tagKind: 'default', target: '24 vacancies', ip: '91.108.x.x', corrId: 'c0a2...9f' },
  { id: 'a4', time: '08:00:09', actor: 'root', action: 'moderation.approve', tagKind: 'ok', target: 'Req:4818', ip: '10.0.x.x', corrId: 'd3e8...77' },
  { id: 'a5', time: '07:42:30', actor: 'e.kuznetsova', action: 'credentials.test', tagKind: 'default', target: 'Cred:hh', ip: '178.22.x.x', corrId: 'e9b1...32' },
  { id: 'a6', time: '06:31:15', actor: 'test12834', action: 'auth.fail x8', tagKind: 'danger', target: '-', ip: '45.13.x.x', corrId: 'f221...aa' },
  { id: 'a7', time: '06:30:02', actor: 'system', action: 'compliance.export', tagKind: 'default', target: 'User:di', ip: 'internal', corrId: '0c7d...12' },
];

// ─── MOCK-MOCK last logins - replace with GET /api/v1/admin/last-logins ───────
const MOCK_MOCK_logins: LoginEntry[] = [
  { id: 'l1', email: 'davea5201@zohomail.com', device: 'desktop', browser: 'Chrome', os: 'macOS', location: 'Москва', time: '09:14' },
  { id: 'l2', email: 'd.ivanov@mail.ru', device: 'mobile', browser: 'Safari', os: 'iOS', location: 'СПб', time: '07:02' },
  { id: 'l3', email: 'root@jobpilot.io', device: 'desktop', browser: 'Firefox', os: 'Linux', location: 'VPN', time: '08:00' },
];

// ─── MOCK-MOCK suspicious - replace with GET /api/v1/admin/suspicious ────────
const MOCK_MOCK_suspicious: SuspiciousEntry[] = [
  { id: 's1', title: '8 неудачных входов подряд', detail: 'test12834@tempmail.io · 45.13.x.x · 06:31', kind: 'brute' },
  { id: 's2', title: 'Вход из новой гео-зоны', detail: 'e.kuznetsova · сменилась страна за 2ч', kind: 'geo' },
];

// ─── MOCK-MOCK blacklist - replace with GET /api/v1/admin/blacklist ───────────
const MOCK_MOCK_blacklist: BlacklistEntry[] = [
  { id: 'b1', initials: 'tt', email: 'test12834@tempmail.io', note: 'забанен 18.06 · брутфорс' },
  { id: 'b2', initials: 'sp', email: 'spam.bot@mailinator.com', note: 'забанен 12.06 · спам-регистрации' },
];

// ─── Audit tag ────────────────────────────────────────────────────────────────

function AuditTag({ action, kind }: { action: string; kind: AuditTagKind }) {
  return <span className={`act-tag${kind !== 'default' ? ` ${kind}` : ''}`}>{action}</span>;
}

// ─── Audit log card ───────────────────────────────────────────────────────────

function AuditLogCard() {
  const [actionFilter, setActionFilter] = useState('all');

  const filtered = actionFilter === 'all'
    ? MOCK_MOCK_audit
    : MOCK_MOCK_audit.filter((a) => a.action.startsWith(actionFilter));

  return (
    <Card>
      <CardHead
        title="Журнал аудита"
        actions={
          <select
            className="input"
            style={{ width: 'auto' }}
            value={actionFilter}
            onChange={(e) => setActionFilter(e.target.value)}
          >
            <option value="all">Все действия</option>
            <option value="auth">auth</option>
            <option value="moderation">moderation</option>
            <option value="credentials">credentials</option>
          </select>
        }
      />
      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Время</th>
              <th>Actor</th>
              <th>Действие</th>
              <th>Объект</th>
              <th>IP</th>
              <th>corr-id</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((entry) => (
              <tr key={entry.id} className="audit-row">
                <td>{entry.time}</td>
                <td>{entry.actor}</td>
                <td><AuditTag action={entry.action} kind={entry.tagKind} /></td>
                <td>{entry.target}</td>
                <td>{entry.ip}</td>
                <td className="cid">{entry.corrId}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

// ─── Device icon ─────────────────────────────────────────────────────────────

function DeviceIcon({ device }: { device: LoginDevice }) {
  return device === 'mobile'
    ? <DeviceMobile size={16} color="var(--muted)" />
    : <Desktop size={16} color="var(--muted)" />;
}

// ─── Last logins card ─────────────────────────────────────────────────────────

function LastLoginsCard() {
  return (
    <Card>
      <CardHead title="Последние входы" />
      <div className="card-body" style={{ paddingTop: 8 }}>
        {MOCK_MOCK_logins.map((entry) => (
          <div key={entry.id} className="login-row">
            <span className="li">
              <DeviceIcon device={entry.device} />
            </span>
            <div>
              <div className="le">{entry.email}</div>
              <div className="lm">{entry.browser} · {entry.os} · {entry.location}</div>
            </div>
            <span className="lt">{entry.time}</span>
          </div>
        ))}
      </div>
    </Card>
  );
}

// ─── Suspicious activity card ─────────────────────────────────────────────────

function SuspiciousCard() {
  return (
    <Card>
      <CardHead
        title="Подозрительная активность"
        // MOCK-MOCK: count from GET /api/v1/admin/suspicious?count=true
        actions={<Badge tone="red" dot>{MOCK_MOCK_suspicious.length.toString()}</Badge>}
      />
      {MOCK_MOCK_suspicious.map((entry) => (
        <div key={entry.id} className="susp">
          <span className="si">
            {entry.kind === 'brute' ? (
              <svg viewBox="0 0 24 24" fill="none" stroke="var(--danger)" strokeWidth="2" strokeLinecap="round">
                <rect x="3" y="11" width="18" height="10" rx="2" />
                <path d="M7 11V8a5 5 0 0 1 10 0v3" />
              </svg>
            ) : (
              <MapPin size={17} color="var(--danger)" />
            )}
          </span>
          <div>
            <div className="st">{entry.title}</div>
            <div className="sd">{entry.detail}</div>
          </div>
        </div>
      ))}
    </Card>
  );
}

// ─── Blacklist card ───────────────────────────────────────────────────────────

function BlacklistCard() {
  // MOCK-MOCK: unban wires to DELETE /api/v1/admin/blacklist/{id}
  const [items, setItems] = useState<BlacklistEntry[]>(MOCK_MOCK_blacklist);

  function handleUnban(id: string) {
    setItems((prev) => prev.filter((b) => b.id !== id));
  }

  return (
    <Card>
      <CardHead
        title="Чёрный список"
        actions={
          <Button variant="ghost" size="sm">Управление</Button>
        }
      />
      <div className="card-body" style={{ paddingTop: 8 }}>
        {items.map((entry) => (
          <div key={entry.id} className="bl-row">
            <span className="av" style={{ width: 32, height: 32, borderRadius: 9, fontSize: 11, background: 'var(--danger-soft)', color: 'var(--danger)' }}>
              {entry.initials}
            </span>
            <div style={{ flex: 1 }}>
              <div className="be">{entry.email}</div>
              <div className="bm">{entry.note}</div>
            </div>
            <Button variant="ghost" size="sm" onClick={() => handleUnban(entry.id)}>Снять</Button>
          </div>
        ))}
        {items.length === 0 && (
          <p style={{ color: 'var(--muted)', fontSize: 13, padding: '8px 0' }}>Чёрный список пуст</p>
        )}
      </div>
    </Card>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function AdminSecurityPage() {
  return (
    <>
      <PageHeader
        crumb="Безопасность"
        title="Аудит и безопасность"
        // MOCK-MOCK: event count and suspicious count from GET /api/v1/admin/audit-log/summary
        sub="94 128 событий · 2 подозрительных за сутки"
        actions={
          // MOCK-MOCK: export wires to GET /api/v1/admin/audit-log/export?format=csv
          <Button variant="secondary">
            <DownloadSimple size={15} />
            Экспорт CSV
          </Button>
        }
      />

      <div className="sec-grid">
        {/* Left column: audit log */}
        <AuditLogCard />

        {/* Right column: logins + suspicious + blacklist */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          <LastLoginsCard />
          <SuspiciousCard />
          <BlacklistCard />
        </div>
      </div>
    </>
  );
}
