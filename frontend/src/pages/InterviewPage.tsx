import { useState } from 'react';
import {
  Code,
  Brain,
  Briefcase,
  Check,
  ArrowCounterClockwise,
  Lightning,
  ChatCircle,
  CheckCircle,
  PlusCircle,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Card, Empty, Skeleton } from '@/components/ui';
import {
  useInterviewSessions,
  useInterviewSession,
  useCreateInterviewSession,
  useSubmitAnswer,
} from '@/lib/hooks/useInterview';
import type { InterviewQA, QuestionKind } from '@/lib/api/interview';

// InterviewPage - 1:1 with design/app/interview.html (TZ §22).
// Data from GET/POST /api/v1/interview/sessions, GET /interview/sessions/{id},
// POST /interview/sessions/{id}/answer.

// MOCK-MOCK: sample session used while API loads or returns empty.
// Replace with real session from POST /api/v1/interview/sessions.
const MOCK_MOCK_session = {
  id: 'mock-session-1',
  role: 'Senior Python Developer',
  company: 'Яндекс',
  qa: [
    {
      id: 'mock-q1',
      order: 1,
      kind: 'tech' as QuestionKind,
      question: 'Расскажите про устройство event loop в asyncio',
      answer: 'Event loop - это центральный механизм asyncio...',
      feedback: {
        score: 9,
        score_label: 'отличный ответ',
        what_good: ['Точно описали механизм планировщика', 'Упомянули coroutine и Future'],
        improve: ['Добавьте про uvloop как альтернативу', 'Расскажите про блокирующие операции'],
        reference: 'Эталонный ответ включает: event loop pool, handle/callback очередь, интеграцию с OS epoll/kqueue.',
        followup_question: null,
      },
      followup: null,
      parent_id: null,
    },
    {
      id: 'mock-q2',
      order: 2,
      kind: 'tech' as QuestionKind,
      question: 'Чем GIL мешает многопоточности?',
      answer: 'GIL (Global Interpreter Lock) блокирует выполнение...',
      feedback: {
        score: 8,
        score_label: 'сильный ответ',
        what_good: ['Правильно описали суть GIL'],
        improve: ['Упомяните обходы через multiprocessing или C-extensions'],
        reference: 'Ключевое: GIL - мьютекс в CPython, освобождается при I/O; для CPU-bound - multiprocessing.',
        followup_question: null,
      },
      followup: null,
      parent_id: null,
    },
    {
      id: 'mock-q3',
      order: 3,
      kind: 'tech' as QuestionKind,
      question: 'Как индексировать запрос с JOIN под нагрузку?',
      answer: 'Для JOIN важно индексировать join-ключи...',
      feedback: null,
      followup: null,
      parent_id: null,
    },
    {
      id: 'mock-q4',
      order: 4,
      kind: 'exp' as QuestionKind,
      question: 'Опишите ваш опыт построения event-driven обмена на Kafka: какие гарантии доставки выбирали и почему?',
      answer: null,
      feedback: null,
      followup: null,
      parent_id: null,
    },
    {
      id: 'mock-q5',
      order: 5,
      kind: 'beh' as QuestionKind,
      question: 'Как вы решали конфликт в команде?',
      answer: null,
      feedback: null,
      followup: null,
      parent_id: null,
    },
    {
      id: 'mock-q6',
      order: 6,
      kind: 'tech' as QuestionKind,
      question: 'Гарантии доставки в распределённых системах',
      answer: null,
      feedback: null,
      followup: null,
      parent_id: null,
    },
    {
      id: 'mock-q7',
      order: 7,
      kind: 'exp' as QuestionKind,
      question: 'Расскажите про самый сложный баг в проде',
      answer: null,
      feedback: null,
      followup: null,
      parent_id: null,
    },
    {
      id: 'mock-q8',
      order: 8,
      kind: 'beh' as QuestionKind,
      question: 'Почему хотите уйти с текущего места?',
      answer: null,
      feedback: null,
      followup: null,
      parent_id: null,
    },
  ] as InterviewQA[],
};

// ─── Kind label and CSS class ─────────────────────────────────────────────────

function kindLabel(k: QuestionKind): string {
  if (k === 'tech') return 'Технический';
  if (k === 'beh') return 'Поведенческий';
  return 'По опыту';
}

function kindClass(k: QuestionKind): string {
  if (k === 'tech') return 'qkind tech';
  if (k === 'beh') return 'qkind beh';
  return 'qkind exp';
}

function kindTagClass(k: QuestionKind): string {
  if (k === 'tech') return 'ktag tech';
  return 'ktag';
}

// ─── Question kind icon ───────────────────────────────────────────────────────

function KindIcon({ kind }: { kind: QuestionKind }) {
  if (kind === 'tech') return <Code size={12} weight="bold" />;
  if (kind === 'beh') return <Brain size={12} weight="bold" />;
  return <Briefcase size={12} weight="bold" />;
}

// ─── Question sidebar item ────────────────────────────────────────────────────

function QuestionItem({
  qa,
  index,
  isActive,
  onClick,
}: {
  qa: InterviewQA;
  index: number;
  isActive: boolean;
  onClick: () => void;
}) {
  const isDone = qa.answer !== null;
  const cls = `qi${isDone ? ' done' : ''}${isActive ? ' act' : ''}`;

  return (
    <div className={cls} onClick={onClick}>
      <span className="qn">{isDone ? <Check size={12} weight="bold" /> : index + 1}</span>
      <div className="qx">
        {qa.question}
        <div className={kindClass(qa.kind)}>{kindLabel(qa.kind)}</div>
      </div>
    </div>
  );
}

// ─── AI Feedback panel ────────────────────────────────────────────────────────

function FeedbackPanel({ qa }: { qa: InterviewQA }) {
  const { feedback } = qa;
  if (!feedback) return null;

  const scoreColor = feedback.score >= 8 ? 'var(--ok)' : feedback.score >= 6 ? 'var(--warn)' : 'var(--danger)';

  return (
    <div className="fb">
      <span className="ai-tag">
        <span className="sp">
          <Lightning size={11} weight="fill" style={{ color: '#fff' }} />
        </span>
        Разбор ответа
      </span>
      <div className="fb-grade">
        <span className="g" style={{ color: scoreColor }}>{feedback.score}</span>
        <span className="gl">{feedback.score_label}</span>
      </div>
      <div className="fb-list">
        {feedback.what_good.map((txt, i) => (
          <div key={i} className="fb-row good">
            <span className="fic">
              <CheckCircle size={12} weight="bold" />
            </span>
            {txt}
          </div>
        ))}
        {feedback.improve.map((txt, i) => (
          <div key={i} className="fb-row imp">
            <span className="fic">
              <PlusCircle size={12} weight="bold" />
            </span>
            {txt}
          </div>
        ))}
      </div>
      <div className="fb-ref">
        <b>Эталонный ориентир:</b> {feedback.reference}
      </div>
      {feedback.followup_question && (
        <div className="followup">
          <ChatCircle size={16} weight="duotone" />
          Уточняющий вопрос: {feedback.followup_question}
        </div>
      )}
    </div>
  );
}

// ─── Current question panel ───────────────────────────────────────────────────

function QuestionPanel({
  qa,
  index,
  total,
  sessionId,
  onSkip,
  onNext,
}: {
  qa: InterviewQA;
  index: number;
  total: number;
  sessionId: string;
  onSkip: () => void;
  onNext: () => void;
}) {
  const [answer, setAnswer] = useState(qa.answer ?? '');
  const { mutate: submitAnswer, isPending } = useSubmitAnswer(sessionId);

  function handleSubmit() {
    if (!answer.trim() || sessionId.startsWith('mock-')) return;
    submitAnswer({ question_id: qa.id, answer });
  }

  return (
    <section>
      <div className="card qcard">
        <span className={kindTagClass(qa.kind)}>
          <KindIcon kind={qa.kind} />
          {kindLabel(qa.kind)} - вопрос {index + 1} из {total}
        </span>
        <h2>{qa.question}</h2>
        <div className="q-diff">
          {/* MOCK-MOCK: difficulty from session metadata */}
          Сложность: высокая - вопрос подобран под требования вакансии MOCK
        </div>

        {qa.feedback ? (
          <FeedbackPanel qa={qa} />
        ) : (
          <div className="ans-area">
            <div className="input-wrap">
              <label className="input-label">Ваш ответ</label>
              <textarea
                className="input"
                style={{ minHeight: 130 }}
                placeholder="Отвечайте так, как сказали бы на интервью..."
                value={answer}
                onChange={(e) => setAnswer(e.target.value)}
              />
            </div>
            <div className="ans-actions">
              <span className="sp" />
              <button className="btn btn-ghost btn-sm" onClick={onSkip}>
                <ArrowCounterClockwise size={15} weight="bold" />
                Пропустить
              </button>
              <button
                className="btn btn-primary"
                onClick={handleSubmit}
                disabled={isPending || !answer.trim()}
              >
                <Lightning size={15} weight="bold" />
                {isPending ? 'Анализирую...' : 'Разобрать ответ'}
              </button>
            </div>
          </div>
        )}
      </div>

      {qa.feedback && (
        <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 14 }}>
          <button className="btn btn-primary" onClick={onNext} disabled={index + 1 >= total}>
            {index + 1 < total ? 'Следующий вопрос' : 'Завершить'}
          </button>
        </div>
      )}
    </section>
  );
}

// ─── New session form ─────────────────────────────────────────────────────────

function NewSessionForm({ onCreated }: { onCreated: (id: string) => void }) {
  const [role, setRole] = useState('');
  const [stack, setStack] = useState('');
  const { mutate: create, isPending } = useCreateInterviewSession();

  function handleStart() {
    if (!role.trim()) return;
    create(
      { role, stack: stack.split(',').map((s) => s.trim()).filter(Boolean), mode: 'list' },
      { onSuccess: (res) => { if (res?.data?.id) onCreated(res.data.id); } },
    );
  }

  return (
    <Card>
      <div style={{ padding: '28px 24px', display: 'flex', flexDirection: 'column', gap: 18, maxWidth: 480 }}>
        <div>
          <h2 style={{ fontSize: 18, marginBottom: 4 }}>Новая сессия</h2>
          <p style={{ fontSize: 13, color: 'var(--muted)' }}>
            AI сгенерирует вопросы под роль и стек. Или выберите существующую сессию из списка.
          </p>
        </div>
        <div className="input-wrap">
          <label className="input-label">Роль / должность</label>
          <input
            className="input"
            placeholder="Senior Python Developer"
            value={role}
            onChange={(e) => setRole(e.target.value)}
          />
        </div>
        <div className="input-wrap">
          <label className="input-label">Стек (через запятую)</label>
          <input
            className="input"
            placeholder="Python, FastAPI, PostgreSQL, Kafka"
            value={stack}
            onChange={(e) => setStack(e.target.value)}
          />
        </div>
        <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
          <button
            className="btn btn-primary"
            onClick={handleStart}
            disabled={isPending || !role.trim()}
          >
            <Lightning size={15} weight="bold" />
            {isPending ? 'Генерирую...' : 'Начать подготовку'}
          </button>
        </div>
      </div>
    </Card>
  );
}

// ─── Root export ─────────────────────────────────────────────────────────────

export function InterviewPage() {
  const [mode, setMode] = useState<'list' | 'dialog'>('list');
  const [activeSession, setActiveSession] = useState<string | null>(null);
  const [activeQIndex, setActiveQIndex] = useState(0);

  const { data: sessions, isLoading: loadingSessions } = useInterviewSessions();
  const { data: sessionDetail, isLoading: loadingDetail } = useInterviewSession(activeSession);

  // Use real session detail or MOCK-MOCK fallback
  // MOCK-MOCK: remove mock session once POST /api/v1/interview/sessions is confirmed
  const qaList: InterviewQA[] = sessionDetail?.data?.qa ?? (activeSession?.startsWith('mock-') ? MOCK_MOCK_session.qa : []);
  const sessionCompany = activeSession?.startsWith('mock-') ? MOCK_MOCK_session.company : '';

  const doneCount = qaList.filter((q) => q.answer !== null).length;
  const progressPct = qaList.length > 0 ? Math.round((doneCount / qaList.length) * 100) : 0;

  function handleSkip() {
    if (activeQIndex < qaList.length - 1) setActiveQIndex((i) => i + 1);
  }

  function handleNext() {
    if (activeQIndex < qaList.length - 1) setActiveQIndex((i) => i + 1);
  }

  const role = sessionDetail?.data?.role ?? (activeSession?.startsWith('mock-') ? MOCK_MOCK_session.role : '');
  const crumb = role
    ? `${role}${sessionCompany ? ' - ' + sessionCompany : ''}`
    : 'Интервью';

  const sub = qaList.length > 0
    ? `${qaList.length} вопросов - грейд Senior`
    : undefined;

  // If no active session yet, show session list or new session form
  if (activeSession === null) {
    return (
      <>
        <PageHeader
          crumb="Работа"
          title="Подготовка к интервью"
          sub="AI-тренажёр на базе вакансии"
        />

        {loadingSessions ? (
          <Card>
            <div style={{ padding: 24, display: 'flex', flexDirection: 'column', gap: 12 }}>
              <Skeleton height={18} width="40%" />
              <Skeleton height={14} width="60%" />
            </div>
          </Card>
        ) : sessions?.data && sessions.data.length > 0 ? (
          <>
            <Card style={{ marginBottom: 18 }}>
              <div style={{ padding: '18px 20px' }}>
                <h3 style={{ fontSize: 16, marginBottom: 14 }}>Мои сессии</h3>
                {sessions.data.map((s) => (
                  <div
                    key={s.id}
                    className="qi"
                    style={{ marginBottom: 8, cursor: 'pointer' }}
                    onClick={() => setActiveSession(s.id)}
                  >
                    <span className={`qn${s.status === 'done' ? ' done' : ''}`}>
                      {s.status === 'done' ? <Check size={12} weight="bold" /> : '?'}
                    </span>
                    <div className="qx">
                      {s.role}
                      <div className="qkind tech">{s.stack.slice(0, 3).join(', ')}</div>
                    </div>
                    <span style={{ fontFamily: "'Geist Mono'", fontSize: 11, color: 'var(--faint)' }}>
                      {new Date(s.created_at).toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' })}
                    </span>
                  </div>
                ))}
              </div>
            </Card>

            {/* MOCK-MOCK: demo session for showing the full UI */}
            <div style={{ marginBottom: 14 }}>
              <button
                className="btn btn-ghost btn-sm"
                onClick={() => setActiveSession('mock-session-1')}
                data-mock="MOCK-MOCK"
              >
                Открыть демо-сессию MOCK
              </button>
            </div>
          </>
        ) : (
          <>
            {/* MOCK-MOCK: demo session button before any real session exists */}
            <div style={{ marginBottom: 14 }}>
              <button
                className="btn btn-ghost btn-sm"
                onClick={() => setActiveSession('mock-session-1')}
                data-mock="MOCK-MOCK"
              >
                Открыть демо-сессию MOCK
              </button>
            </div>
          </>
        )}

        <NewSessionForm onCreated={(id) => { setActiveSession(id); setActiveQIndex(0); }} />
      </>
    );
  }

  // Active session view
  const currentQA = qaList[activeQIndex];

  return (
    <>
      <PageHeader
        crumb={crumb}
        title="Подготовка к интервью"
        sub={sub}
        actions={
          <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
            <div className="mode-seg">
              <button
                className={mode === 'list' ? 'act' : ''}
                onClick={() => setMode('list')}
              >
                По списку
              </button>
              <button
                className={mode === 'dialog' ? 'act' : ''}
                onClick={() => setMode('dialog')}
              >
                Диалог
              </button>
            </div>
            <button className="btn btn-ghost btn-sm" onClick={() => setActiveSession(null)}>
              Назад
            </button>
          </div>
        }
      />

      {loadingDetail ? (
        <Card>
          <div style={{ padding: 24, display: 'flex', flexDirection: 'column', gap: 12 }}>
            {[0, 1, 2, 3].map((i) => <Skeleton key={i} height={14} width="80%" />)}
          </div>
        </Card>
      ) : qaList.length === 0 ? (
        <Empty
          title="Нет вопросов"
          description="Сессия пуста. Создайте новую."
          icon={<ChatCircle size={26} weight="duotone" />}
        />
      ) : (
        <div className="iv-layout">
          {/* Question sidebar */}
          <aside className="card qlist">
            <h3>Вопросы</h3>
            <div className="meta">
              {doneCount} из {qaList.length} пройдено
            </div>
            <div className="q-prog">
              <i style={{ width: `${progressPct}%` }} />
            </div>
            {qaList.map((qa, i) => (
              <QuestionItem
                key={qa.id}
                qa={qa}
                index={i}
                isActive={i === activeQIndex}
                onClick={() => setActiveQIndex(i)}
              />
            ))}
          </aside>

          {/* Current question */}
          {currentQA && (
            <QuestionPanel
              qa={currentQA}
              index={activeQIndex}
              total={qaList.length}
              sessionId={activeSession}
              onSkip={handleSkip}
              onNext={handleNext}
            />
          )}
        </div>
      )}
    </>
  );
}
