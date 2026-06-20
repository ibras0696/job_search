import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Card, Skeleton } from '@/components/ui';
import { useApplicationDetail, useFollowupSettings, useConfirmFollowup } from '@/lib/hooks/useApplication';
import type { ApplicationDetail, ApplicationEvent } from '@/lib/api/applications';

// ApplicationPage - 1:1 with design/app/application.html (TZ §22).
// Data loaded from GET /api/v1/applications/{id}.
// Follow-up settings from GET /api/v1/applications/followup-settings.

// ─── MOCK-MOCK: application detail - replace with GET /api/v1/applications/{id} ─
const MOCK_MOCK_application = {
  id: '1',
  vacancy: {
    id: '1',
    title: 'Senior Python Developer',
    company: 'Яндекс',
    company_initials: 'YD',
    company_color: '#5b3df5',
    source: 'hh.ru',
  },
  status: 'replied' as const,
  cover_letter:
    'Здравствуйте!\n\nУвидел вашу вакансию Senior Python Developer и хочу откликнуться. Последние 4 года я разрабатываю высоконагруженные сервисы на Python и FastAPI, проектировал async-архитектуру с PostgreSQL под нагрузку до 5k RPS.\n\nОсобенно интересен ваш event-driven контур на Kafka - близко к тому, что я строил в pet-проектах и хочу развивать в продакшене.\n\nГотов обсудить детали. Спасибо!',
  events: [
    { id: 'e1', type: 'sent' as const, occurred_at: '17 июня, 14:32', payload: null },
    { id: 'e2', type: 'viewed' as const, occurred_at: '17 июня, 18:05', payload: null },
    { id: 'e3', type: 'replied' as const, occurred_at: '18 июня, 10:14', payload: null },
  ],
  messages: [
    {
      id: 'm1',
      direction: 'outbound' as const,
      author: 'Вы',
      body: 'Здравствуйте! Откликаюсь на вакансию Senior Python Developer...',
      received_at: '17 июня, 14:32',
    },
    {
      id: 'm2',
      direction: 'inbound' as const,
      author: 'HR',
      body: 'Добрый день! Спасибо за отклик, резюме посмотрели. Подскажите, есть ли у вас коммерческий опыт с Kafka?',
      received_at: '18 июня, 10:14',
    },
  ],
  sent_at: '17 июня, 14:32',
  followup_attempts: [
    {
      id: 'fa1',
      attempt_no: 1,
      status: 'drafted' as const,
      scheduled_for: '23 июня',
      sent_at: null,
      message_draft:
        'Черновик: "Здравствуйте, Мария! Подскажу: коммерческого опыта с Kafka пока нет, но я активно изучал её на pet-проектах..."',
    },
  ],
};

// MOCK-MOCK: follow-up settings - replace with GET /api/v1/applications/followup-settings
const MOCK_MOCK_followup_settings = {
  enabled: true,
  delay_days: 5,
  max_followups: 2,
  mode: 'suggest' as const,
  tone: 'friendly',
};

// ─── Funnel stage config ──────────────────────────────────────────────────────

interface StageConfig {
  type: ApplicationEvent['type'];
  label: string;
  icon: React.ReactNode;
}

function IconSent() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" style={{ width: 13, height: 13 }}>
      <path d="M22 2 11 13M22 2l-7 20-4-9-9-4 20-7Z" />
    </svg>
  );
}

function IconEye() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" style={{ width: 13, height: 13 }}>
      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8Z" />
      <circle cx="12" cy="12" r="3" />
    </svg>
  );
}

function IconChat() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" style={{ width: 13, height: 13 }}>
      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2Z" />
    </svg>
  );
}

function IconStar() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" style={{ width: 13, height: 13 }}>
      <path d="M5 12l5 5L20 7" />
    </svg>
  );
}

function IconChevLeft() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 14, height: 14 }}>
      <path d="M15 6l-6 6 6 6" />
    </svg>
  );
}

function IconEmail() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 17, height: 17 }}>
      <path d="M4 6h16v12H4z" />
      <path d="M4 7l8 6 8-6" />
    </svg>
  );
}

function IconBolt() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 14, height: 14 }}>
      <path d="M13 3L4 14h7l-1 7 10-12h-7l0-6Z" />
    </svg>
  );
}

function IconRefresh() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 16, height: 16 }}>
      <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
      <path d="M3 3v5h5" />
    </svg>
  );
}

function IconClock() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 14, height: 14 }}>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </svg>
  );
}

function IconCheck() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 15, height: 15 }}>
      <path d="M5 12l5 5L20 7" />
    </svg>
  );
}

const STAGE_CONFIGS: StageConfig[] = [
  { type: 'sent', label: 'Отправлен', icon: <IconSent /> },
  { type: 'viewed', label: 'Просмотрен', icon: <IconEye /> },
  { type: 'replied', label: 'Ответ работодателя', icon: <IconChat /> },
  { type: 'invited', label: 'Приглашение', icon: <IconStar /> },
];

// ─── Timeline ─────────────────────────────────────────────────────────────────

function ApplicationTimeline({
  events,
}: {
  events: ApplicationEvent[];
}) {
  const doneTypeSet = new Set<string>(events.map((e) => e.type));
  const curType = events[events.length - 1]?.type;

  return (
    <div className="timeline">
      {/* MOCK-MOCK: timeline events from GET /api/v1/applications/{id} events[] */}
      {STAGE_CONFIGS.map((stage) => {
        const event = events.find((e) => e.type === stage.type);
        const isDone = doneTypeSet.has(stage.type);
        const isCur = stage.type === curType;
        const isWait = !isDone;
        const cls = isCur ? 'cur' : isDone ? 'done' : isWait ? 'wait' : '';

        return (
          <div key={stage.type} className={`tev ${cls}`}>
            <span className="dot">{(isDone || isCur) && stage.icon}</span>
            <div>
              <div className="tx">{stage.label}
                {stage.type === 'replied' && isDone && (
                  <span style={{ color: 'var(--faint)', fontFamily: 'Geist Mono', fontSize: 10, marginLeft: 6 }}>- засчитан как лид</span>
                )}
              </div>
              <div className="td">
                {event ? event.occurred_at : 'ожидается'}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ─── Correspondence thread ────────────────────────────────────────────────────

function Thread({
  messages,
}: {
  messages: ApplicationDetail['messages'];
}) {
  const [reply, setReply] = useState('');

  return (
    <div className="card sec-block">
      <h2>
        <IconChat />
        Переписка
      </h2>
      {/* MOCK-MOCK: messages from GET /api/v1/applications/{id} messages[] */}
      <div className="thread" data-mock="MOCK-MOCK">
        {messages.map((msg) => (
          <div key={msg.id} className={`msg ${msg.direction === 'inbound' ? 'in' : 'out'}`}>
            <span className="mav">{msg.direction === 'outbound' ? 'Вы' : 'HR'}</span>
            <div>
              <div className="bubble">{msg.body}</div>
              <div className="mt">{msg.received_at}{msg.direction === 'inbound' ? ' - ' + msg.author : ' - отправлено'}</div>
            </div>
          </div>
        ))}
      </div>
      <div className="reply-row">
        <textarea
          className="input"
          rows={2}
          placeholder="Написать ответ..."
          value={reply}
          onChange={(e) => setReply(e.target.value)}
        />
        <button className="btn btn-primary">
          <IconSent />
        </button>
      </div>
      <span className="assist-hint">
        <IconBolt />
        Попросить AI-ассистента сформулировать ответ
      </span>
    </div>
  );
}

// ─── Follow-up card ───────────────────────────────────────────────────────────

function FollowupCard({
  attempts,
  applicationId,
}: {
  attempts: ApplicationDetail['followup_attempts'];
  applicationId: string;
}) {
  const { data: settings } = useFollowupSettings();
  const confirmFollowup = useConfirmFollowup();

  // MOCK-MOCK: followup settings from GET /api/v1/applications/followup-settings
  const active = settings ?? MOCK_MOCK_followup_settings;
  const [enabled, setEnabled] = useState(active.enabled);

  const draftAttempt = attempts.find((a) => a.status === 'drafted');

  function handleConfirm() {
    if (draftAttempt) {
      confirmFollowup.mutate({ id: applicationId, attemptId: draftAttempt.id });
    }
  }

  return (
    <div className="card fu">
      <h2 style={{ fontSize: 14.5, display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
        <IconRefresh />
        Авто follow-up
      </h2>
      <div className="toggle-wrap" style={{ marginBottom: 4 }}>
        <span className="toggle-label" style={{ fontSize: 13.5 }}>
          Напоминание {enabled ? 'включено' : 'выключено'}
        </span>
        <label className="toggle" style={{ marginLeft: 'auto' }}>
          <input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} />
          <span className="toggle-track" />
        </label>
      </div>
      {/* MOCK-MOCK: followup config from GET /api/v1/applications/followup-settings */}
      <p style={{ fontSize: 12.5, color: 'var(--muted)' }} data-mock="MOCK-MOCK">
        Режим <b>{active.mode}</b> - через {active.delay_days} дней без ответа - максимум {active.max_followups} напоминания
      </p>
      {draftAttempt?.message_draft && (
        <>
          <div className="fu-draft">{draftAttempt.message_draft}</div>
          <button
            className="btn btn-primary btn-sm"
            style={{ width: '100%', justifyContent: 'center' }}
            onClick={handleConfirm}
            disabled={confirmFollowup.isPending}
          >
            <IconCheck />
            {confirmFollowup.isPending ? 'Отправляем...' : 'Подтвердить и отправить'}
          </button>
        </>
      )}
      {/* MOCK-MOCK: attempt schedule from GET /api/v1/applications/{id} followup_attempts[] */}
      <div className="fu-attempts" data-mock="MOCK-MOCK">
        {attempts.map((a) => (
          <div key={a.id} className="fu-att">
            <IconClock />
            Попытка {a.attempt_no} - запланирована на {a.scheduled_for}
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Right sidebar (timeline + follow-up) ─────────────────────────────────────

function RightSidebar({
  application,
}: {
  application: ApplicationDetail;
}) {
  const statusLabels: Record<string, string> = {
    sent: 'Отправлен',
    viewed: 'Просмотрен',
    replied: 'Ответ получен',
    invited: 'Приглашение',
    rejected: 'Отказ',
    failed: 'Ошибка',
    draft: 'Черновик',
  };

  return (
    <aside className="tl">
      <div className="card tl-card">
        {/* MOCK-MOCK: status badge from application.status */}
        <span className="status-pill badge-blue" data-mock="MOCK-MOCK">
          <span className="dot" style={{ background: 'var(--accent)', width: 6, height: 6, borderRadius: '50%', display: 'inline-block' }} />
          {statusLabels[application.status] ?? application.status}
        </span>
        {/* MOCK-MOCK: events from GET /api/v1/applications/{id} events[] */}
        <ApplicationTimeline events={application.events} />
      </div>
      {/* MOCK-MOCK: followup data from GET /api/v1/applications/{id} followup_attempts[] */}
      <FollowupCard attempts={application.followup_attempts} applicationId={application.id} />
    </aside>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function ApplicationPage() {
  const { id } = useParams<{ id?: string }>();
  const { data: detail, isLoading } = useApplicationDetail(id ?? null);

  // MOCK-MOCK: application data from GET /api/v1/applications/{id}
  // Using static fixture until route param resolves and backend returns data.
  const application: ApplicationDetail = detail ?? (MOCK_MOCK_application as unknown as ApplicationDetail);

  return (
    <div>
      <div className="top" style={{ marginBottom: 0 }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 14 }}>
          <div>
            <Link className="back" to="/funnel">
              <IconChevLeft />
              К воронке
            </Link>
          </div>
        </div>
      </div>

      {isLoading ? (
        <div className="app-layout">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            {[0, 1, 2].map((i) => <Card key={i}><Skeleton height={120} /></Card>)}
          </div>
          <div><Card><Skeleton height={300} /></Card></div>
        </div>
      ) : (
        <div className="app-layout">
          {/* LEFT */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            {/* Vacancy header */}
            <div className="card ahead">
              {/* MOCK-MOCK: company logo color/initials from vacancy data */}
              <span
                className="ahead-logo"
                style={{ background: application.vacancy.company_color }}
                data-mock="MOCK-MOCK"
              >
                {application.vacancy.company_initials}
              </span>
              <div style={{ flex: 1 }}>
                <h1>{application.vacancy.title}</h1>
                {/* MOCK-MOCK: company + sent_at from GET /api/v1/applications/{id} */}
                <div className="co">{application.vacancy.company} - отклик от {application.sent_at}</div>
              </div>
              <Link className="btn btn-ghost btn-sm" to={`/vacancy/${application.vacancy.id}`}>
                Вакансия
              </Link>
            </div>

            {/* Cover letter */}
            <div className="card sec-block">
              <h2>
                <IconEmail />
                Сопроводительное письмо
              </h2>
              {/* MOCK-MOCK: cover_letter from GET /api/v1/applications/{id} */}
              <div className="letter" data-mock="MOCK-MOCK">{application.cover_letter}</div>
            </div>

            {/* Thread */}
            {/* MOCK-MOCK: messages from GET /api/v1/applications/{id} messages[] */}
            <Thread messages={application.messages} />
          </div>

          {/* RIGHT */}
          <RightSidebar application={application} />
        </div>
      )}
    </div>
  );
}
