import { useState } from 'react';
import {
  CheckCircle,
  ShieldCheck,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Card, Tabs } from '@/components/ui';

// ─── AdminModerationPage - 1:1 with design/app/admin-moderation.html ─────────
// All moderation request data is MOCK-MOCK (TZ §23) until the real endpoints land.
// Replaces with: GET /api/v1/admin/moderation?status=pending|approved|blacklisted

// ─── Types ────────────────────────────────────────────────────────────────────

type ModStatus = 'pending' | 'approved' | 'rejected' | 'blacklisted';

interface ModerationRequest {
  id: string;
  requestNo: number;
  email: string;
  initials: string;
  avatarBg?: string;
  avatarColor?: string;
  date: string;
  consentVersion?: string;
  suspicious?: boolean;
  suspiciousNote?: string;
  status: ModStatus;
}

// ─── MOCK-MOCK dataset - replace with GET /api/v1/admin/moderation ────────────
const MOCK_MOCK_requests: ModerationRequest[] = [
  {
    id: 'req-1',
    requestNo: 4821,
    email: 'a.morozov@gmail.com',
    initials: 'am',
    date: '19 июня, 08:14',
    consentVersion: 'v3',
    status: 'pending',
  },
  {
    id: 'req-2',
    requestNo: 4820,
    email: 'e.kuznetsova@yandex.ru',
    initials: 'ek',
    date: '19 июня, 07:52',
    consentVersion: 'v3',
    status: 'pending',
  },
  {
    id: 'req-3',
    requestNo: 4819,
    email: 'test12834@tempmail.io',
    initials: 'tt',
    avatarBg: 'var(--warn-soft)',
    avatarColor: 'var(--warn)',
    date: '19 июня, 06:30',
    suspicious: true,
    suspiciousNote: 'временный домен',
    status: 'pending',
  },
  {
    id: 'req-4',
    requestNo: 4818,
    email: 'd.ivanov@mail.ru',
    initials: 'di',
    date: '18 июня, 22:10',
    consentVersion: 'v3',
    status: 'pending',
  },
  {
    id: 'req-5',
    requestNo: 4817,
    email: 'o.novikova@outlook.com',
    initials: 'on',
    date: '18 июня, 19:45',
    consentVersion: 'v3',
    status: 'pending',
  },
];

// ─── MOCK-MOCK approved/blacklisted stubs ─────────────────────────────────────
const MOCK_MOCK_approved: ModerationRequest[] = [
  {
    id: 'req-a1',
    requestNo: 4816,
    email: 'approved.user@example.com',
    initials: 'au',
    date: '17 июня, 14:00',
    consentVersion: 'v3',
    status: 'approved',
  },
];

const MOCK_MOCK_blacklisted: ModerationRequest[] = [
  {
    id: 'req-b1',
    requestNo: 4812,
    email: 'spam.bot@mailinator.com',
    initials: 'sb',
    avatarBg: 'var(--danger-soft)',
    avatarColor: 'var(--danger)',
    date: '12 июня, 09:11',
    suspicious: true,
    suspiciousNote: 'спам-регистрации',
    status: 'blacklisted',
  },
];

// ─── Tab definitions ───────────────────────────────────────────────────────────

const TAB_ITEMS = [
  { id: 'pending', label: 'Ожидают' },
  { id: 'approved', label: 'Одобренные' },
  { id: 'blacklisted', label: 'ЧС' },
];

// ─── Icon helpers ─────────────────────────────────────────────────────────────

function IconConsent() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" style={{ width: 12, height: 12 }}>
      <path d="M5 12l5 5L20 7" />
    </svg>
  );
}

function IconX() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" style={{ width: 14, height: 14 }}>
      <path d="M18 6 6 18M6 6l12 12" />
    </svg>
  );
}

// ─── Single moderation card ───────────────────────────────────────────────────

function ModCard({
  req,
  onApprove,
  onReject,
  onBlacklist,
}: {
  req: ModerationRequest;
  onApprove: (id: string) => void;
  onReject: (id: string) => void;
  onBlacklist: (id: string) => void;
}) {
  return (
    <Card className="mod">
      <span
        className="av"
        style={{
          background: req.avatarBg ?? 'var(--accent-soft)',
          color: req.avatarColor ?? 'var(--accent)',
        }}
      >
        {req.initials}
      </span>

      <div className="info">
        <div className="em">
          {req.email}
          {req.suspicious && (
            <Badge tone="warn" dot>подозрительно</Badge>
          )}
        </div>
        <div className="mt">
          <span>заявка #{req.requestNo}</span>
          <span>{req.date}</span>
          {req.consentVersion ? (
            <span className="ck">
              <IconConsent />
              согласие 152-ФЗ {req.consentVersion}
            </span>
          ) : req.suspiciousNote ? (
            <span>{req.suspiciousNote}</span>
          ) : null}
        </div>
      </div>

      <div className="mod-actions">
        <Button variant="ok" size="sm" onClick={() => onApprove(req.id)}>
          <CheckCircle weight="bold" size={14} />
          Одобрить
        </Button>
        <Button variant="ghost" size="sm" onClick={() => onReject(req.id)}>
          Отклонить
        </Button>
        <Button variant="danger" size="sm" onClick={() => onBlacklist(req.id)}>
          <IconX />
          В ЧС
        </Button>
      </div>
    </Card>
  );
}

// ─── Status-only card (approved / blacklisted tabs) ───────────────────────────

function ModCardReadonly({ req }: { req: ModerationRequest }) {
  const statusLabel = req.status === 'approved' ? 'одобрен' : 'в ЧС';
  const tone = req.status === 'approved' ? 'green' : 'red';

  return (
    <Card className="mod">
      <span
        className="av"
        style={{
          background: req.avatarBg ?? 'var(--accent-soft)',
          color: req.avatarColor ?? 'var(--accent)',
        }}
      >
        {req.initials}
      </span>
      <div className="info">
        <div className="em">
          {req.email}
          <Badge tone={tone} dot>{statusLabel}</Badge>
        </div>
        <div className="mt">
          <span>заявка #{req.requestNo}</span>
          <span>{req.date}</span>
        </div>
      </div>
    </Card>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function AdminModerationPage() {
  const [activeTab, setActiveTab] = useState<string>('pending');

  // MOCK-MOCK: these lists come from GET /api/v1/admin/moderation?status=<tab>
  const [pending, setPending] = useState<ModerationRequest[]>(MOCK_MOCK_requests);
  const approved = MOCK_MOCK_approved;
  const blacklisted = MOCK_MOCK_blacklisted;

  // MOCK-MOCK: approve wires to POST /api/v1/admin/moderation/{id}/approve
  function handleApprove(id: string) {
    setPending((prev) => prev.filter((r) => r.id !== id));
  }

  // MOCK-MOCK: reject wires to POST /api/v1/admin/moderation/{id}/reject
  function handleReject(id: string) {
    setPending((prev) => prev.filter((r) => r.id !== id));
  }

  // MOCK-MOCK: blacklist wires to POST /api/v1/admin/moderation/{id}/blacklist
  function handleBlacklist(id: string) {
    setPending((prev) => prev.filter((r) => r.id !== id));
  }

  const pendingCount = pending.length;

  const tabItems = TAB_ITEMS.map((t) =>
    t.id === 'pending' && pendingCount > 0
      ? { ...t, label: `${t.label}` }
      : t,
  );

  return (
    <>
      <PageHeader
        crumb="Управление"
        title="Модерация регистраций"
        // MOCK-MOCK: pending count from GET /api/v1/admin/moderation?status=pending
        sub={`${pendingCount} заявок ждут решения`}
        actions={
          <div className="tactions">
            <Tabs
              items={tabItems}
              active={activeTab}
              onChange={setActiveTab}
            />
          </div>
        }
      />

      <div className="mod-wrap">
        {activeTab === 'pending' && (
          <>
            {pending.length === 0 ? (
              <Card className="card-body" style={{ padding: '60px 24px', textAlign: 'center', color: 'var(--muted)' }}>
                <ShieldCheck size={40} color="var(--ok)" style={{ marginBottom: 12 }} />
                <p>Все заявки обработаны</p>
              </Card>
            ) : (
              pending.map((req) => (
                <ModCard
                  key={req.id}
                  req={req}
                  onApprove={handleApprove}
                  onReject={handleReject}
                  onBlacklist={handleBlacklist}
                />
              ))
            )}
          </>
        )}

        {activeTab === 'approved' && (
          <>
            {approved.length === 0 ? (
              <Card>
                <div className="empty">
                  <p>Нет одобренных заявок</p>
                </div>
              </Card>
            ) : (
              approved.map((req) => (
                <ModCardReadonly key={req.id} req={req} />
              ))
            )}
          </>
        )}

        {activeTab === 'blacklisted' && (
          <>
            {blacklisted.length === 0 ? (
              <Card>
                <div className="empty">
                  <p>Чёрный список пуст</p>
                </div>
              </Card>
            ) : (
              blacklisted.map((req) => (
                <ModCardReadonly key={req.id} req={req} />
              ))
            )}
          </>
        )}
      </div>
    </>
  );
}
