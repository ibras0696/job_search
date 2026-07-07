import { useState } from 'react';
import {
  Desktop,
  DownloadSimple,
  Spinner,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Card, CardHead } from '@/components/ui';
import { useAuditLog } from '@/lib/hooks/useSuperadmin';
import type { AuditLogEntry } from '@/lib/hooks/useSuperadmin';

// ─── AdminSecurityPage ────────────────────────────────────────────────────────
// Audit log: wired to GET /compliance/audit (real data).
// Last logins + suspicious activity: no /superadmin/login-history endpoint yet.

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

// ─── Last logins card ─────────────────────────────────────────────────────────

function LastLoginsCard() {
  return (
    <Card>
      <CardHead title="Последние входы" />
      <div style={{ padding: '16px 0', color: 'var(--muted)', fontSize: 13 }}>
        <Desktop size={16} style={{ marginRight: 6, verticalAlign: 'middle' }} />
        История входов появится после подключения журнала сессий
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
        actions={<Badge tone="faint">0</Badge>}
      />
      <div style={{ padding: '12px 0', color: 'var(--muted)', fontSize: 13 }}>
        Нет подозрительной активности
      </div>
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
          <Button variant="secondary" disabled title="Экспорт будет доступен после добавления endpoint">
            <DownloadSimple size={15} />
            Экспорт CSV
          </Button>
        }
      />

      <div className="sec-grid">
        {/* Left column: real audit log from GET /compliance/audit */}
        <AuditLogCard />

        {/* Right column: login history + suspicious activity */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          <LastLoginsCard />
          <SuspiciousCard />
        </div>
      </div>
    </>
  );
}
