import { useState } from 'react';
import {
  Desktop,
  DeviceMobile,
  DownloadSimple,
  MapPin,
  Spinner,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Card, CardHead } from '@/components/ui';
import { useAuditLog } from '@/lib/hooks/useSuperadmin';
import type { AuditLogEntry } from '@/lib/hooks/useSuperadmin';

// ─── AdminSecurityPage ────────────────────────────────────────────────────────
// Audit log: wired to GET /compliance/audit (real data).
// Login geo, sessions, suspicious activity, blacklist: MOCK-MOCK - no endpoint exists.

// ─── MOCK-MOCK: last logins ───────────────────────────────────────────────────
// Reason: no /superadmin/last-logins or /admin/sessions endpoint exists (API_CONTRACT.md).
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
const MOCK_MOCK_logins: LoginEntry[] = [
  { id: 'l1', email: 'davea5201@zohomail.com', device: 'desktop', browser: 'Chrome', os: 'macOS', location: 'Москва', time: '-' },
  { id: 'l2', email: 'root@jobpilot.io', device: 'desktop', browser: 'Firefox', os: 'Linux', location: 'VPN', time: '-' },
];

// ─── MOCK-MOCK: suspicious activity ──────────────────────────────────────────
// Reason: no /superadmin/suspicious or /admin/security/alerts endpoint exists (API_CONTRACT.md).
interface SuspiciousEntry {
  id: string;
  title: string;
  detail: string;
  kind: 'brute' | 'geo';
}
const MOCK_MOCK_suspicious: SuspiciousEntry[] = [];

// ─── Audit log action tag classifier ─────────────────────────────────────────

type AuditTagKind = 'default' | 'ok' | 'warn' | 'danger';

function classifyAction(action: string): AuditTagKind {
  if (action.includes('approve') || action.includes('login') || action.includes('grant')) return 'ok';
  if (action.includes('block') || action.includes('fail') || action.includes('error') || action.includes('deny')) return 'danger';
  if (action.includes('revoke') || action.includes('warn')) return 'warn';
  return 'default';
}

function AuditTag({ action, kind }: { action: string; kind: AuditTagKind }) {
  return <span className={`act-tag${kind !== 'default' ? ` ${kind}` : ''}`}>{action}</span>;
}

// ─── Format audit entry fields ────────────────────────────────────────────────

function formatTime(iso: string): string {
  try {
    return new Date(iso).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  } catch {
    return iso;
  }
}

function formatEntityTarget(entry: AuditLogEntry): string {
  if (entry.entity_type && entry.entity_id) {
    return `${entry.entity_type}:${entry.entity_id.slice(0, 8)}`;
  }
  if (entry.entity_type) return entry.entity_type;
  return '-';
}

// ─── Audit log card (real data from GET /compliance/audit) ───────────────────

function AuditLogCard() {
  const [actionFilter, setActionFilter] = useState('all');
  const { data: envelope, isLoading, isError } = useAuditLog();
  const allEntries: AuditLogEntry[] = envelope?.data ?? [];

  const filtered = actionFilter === 'all'
    ? allEntries
    : allEntries.filter((a) => a.action.startsWith(actionFilter));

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
            <option value="user">user</option>
            <option value="compliance">compliance</option>
            <option value="credential">credential</option>
          </select>
        }
      />
      {isLoading && (
        <div style={{ padding: '24px', textAlign: 'center', color: 'var(--muted)' }}>
          <Spinner size={20} />
        </div>
      )}
      {isError && (
        <div style={{ padding: '16px', color: 'var(--danger)', fontSize: 13 }}>
          Ошибка загрузки журнала аудита
        </div>
      )}
      {!isLoading && !isError && filtered.length === 0 && (
        <div style={{ padding: '24px', textAlign: 'center', color: 'var(--muted)', fontSize: 13 }}>
          Нет записей аудита
        </div>
      )}
      {!isLoading && !isError && filtered.length > 0 && (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Время</th>
                <th>Действие</th>
                <th>Сущность</th>
                <th>Тип</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((entry) => {
                const kind = classifyAction(entry.action);
                return (
                  <tr key={entry.id} className="audit-row">
                    <td className="mono">{formatTime(entry.created_at)}</td>
                    <td><AuditTag action={entry.action} kind={kind} /></td>
                    <td>{formatEntityTarget(entry)}</td>
                    <td className="mono" style={{ color: 'var(--muted)' }}>{entry.entity_type ?? '-'}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}

// ─── Device icon ──────────────────────────────────────────────────────────────

function DeviceIcon({ device }: { device: LoginDevice }) {
  return device === 'mobile'
    ? <DeviceMobile size={16} color="var(--muted)" />
    : <Desktop size={16} color="var(--muted)" />;
}

// ─── Last logins card (MOCK-MOCK: no endpoint) ────────────────────────────────

function LastLoginsCard() {
  return (
    // MOCK-MOCK: last logins - no /superadmin/last-logins endpoint exists (API_CONTRACT.md)
    <Card data-mock="MOCK-MOCK">
      <CardHead title="Последние входы" />
      <div className="card-body" style={{ paddingTop: 8 }}>
        {MOCK_MOCK_logins.length === 0 ? (
          <p style={{ color: 'var(--muted)', fontSize: 13 }}>Нет данных о входах</p>
        ) : (
          MOCK_MOCK_logins.map((entry) => (
            <div key={entry.id} className="login-row">
              <span className="li">
                <DeviceIcon device={entry.device} />
              </span>
              <div>
                <div className="le">{entry.email}</div>
                <div className="lm">{entry.browser} - {entry.os} - {entry.location}</div>
              </div>
              <span className="lt">{entry.time}</span>
            </div>
          ))
        )}
      </div>
    </Card>
  );
}

// ─── Suspicious activity card (MOCK-MOCK: no endpoint) ───────────────────────

function SuspiciousCard() {
  return (
    // MOCK-MOCK: suspicious activity - no /superadmin/suspicious endpoint exists (API_CONTRACT.md)
    <Card data-mock="MOCK-MOCK">
      <CardHead
        title="Подозрительная активность"
        actions={<Badge tone="faint">{MOCK_MOCK_suspicious.length.toString()}</Badge>}
      />
      {MOCK_MOCK_suspicious.length === 0 ? (
        <div style={{ padding: '12px 0', color: 'var(--muted)', fontSize: 13 }}>
          Нет подозрительной активности
        </div>
      ) : (
        MOCK_MOCK_suspicious.map((entry) => (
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
        ))
      )}
    </Card>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function AdminSecurityPage() {
  const { data: envelope } = useAuditLog();
  const auditCount = envelope?.data?.length ?? 0;

  return (
    <>
      <PageHeader
        crumb="Безопасность"
        title="Аудит и безопасность"
        sub={auditCount > 0 ? `${auditCount} записей в журнале` : 'журнал аудита'}
        actions={
          // MOCK-MOCK: CSV export - no /compliance/audit/export or /superadmin/audit/export endpoint exists
          <Button variant="secondary" data-mock="MOCK-MOCK">
            <DownloadSimple size={15} />
            Экспорт CSV
          </Button>
        }
      />

      <div className="sec-grid">
        {/* Left column: real audit log from GET /compliance/audit */}
        <AuditLogCard />

        {/* Right column: MOCK-MOCK sections (no endpoints) */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          <LastLoginsCard />
          <SuspiciousCard />
        </div>
      </div>
    </>
  );
}
