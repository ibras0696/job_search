import { useState } from 'react';
import {
  Lightning,
  ChatCircle,
  ArrowLeft,
  CheckCircle,
  Warning,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Card, Empty, Skeleton } from '@/components/ui';
import {
  useInterviewSessions,
  useInterviewSession,
  usePrepInterview,
  useSubmitFeedback,
} from '@/lib/hooks/useInterview';
import { resumesApi } from '@/lib/api/resumes';
import type { Resume } from '@/lib/api/resumes';
import type { InterviewQuestion } from '@/lib/api/interview';
import { useQuery } from '@tanstack/react-query';

// InterviewPage - wired to live backend contract:
// GET  /interview/sessions           -> [{id,resume_id,vacancy_title,model,question_count}]
// POST /interview/prep               REQ {resume_id,vacancy_title,vacancy_text} -> session {questions:[]}
// GET  /interview/sessions/{id}      -> session with questions
// POST /interview/sessions/{id}/feedback  REQ {question,answer} -> {id,model,feedback}
// GET  /resumes (read-only, for resume picker)
// AI calls may error without an LLM credential - handled gracefully.

// ─── Resume picker hook (read-only borrow) ─────────────────────────────────

function useResumes() {
  return useQuery({
    queryKey: ['resumes'],
    queryFn: () => resumesApi.list().then((r) => r.data),
    staleTime: 5 * 60 * 1000,
  });
}

// ─── Session list ─────────────────────────────────────────────────────────────

function SessionList({ onSelect }: { onSelect: (id: string) => void }) {
  const { data: resp, isLoading } = useInterviewSessions();
  const sessions = resp?.data ?? [];

  if (isLoading) {
    return (
      <Card style={{ marginBottom: 18 }}>
        <div style={{ padding: 24, display: 'flex', flexDirection: 'column', gap: 12 }}>
          <Skeleton height={18} width="40%" />
          <Skeleton height={14} width="60%" />
          <Skeleton height={14} width="50%" />
        </div>
      </Card>
    );
  }

  if (sessions.length === 0) return null;

  return (
    <Card style={{ marginBottom: 18 }}>
      <div style={{ padding: '18px 20px' }}>
        <h3 style={{ fontSize: 16, marginBottom: 14 }}>Мои сессии</h3>
        {sessions.map((s) => (
          <div
            key={s.id}
            className="qi"
            style={{ marginBottom: 8, cursor: 'pointer' }}
            onClick={() => onSelect(s.id)}
          >
            <span className="qn">{s.question_count}</span>
            <div className="qx">
              {s.vacancy_title}
              <div className="qkind tech">модель: {s.model}</div>
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}

// ─── New prep form ─────────────────────────────────────────────────────────────

function PrepForm({ onCreated }: { onCreated: (id: string) => void }) {
  const [vacancyTitle, setVacancyTitle] = useState('');
  const [vacancyText, setVacancyText] = useState('');
  const [resumeId, setResumeId] = useState('');

  const { data: resumesResp, isLoading: loadingResumes } = useResumes();
  const resumes: Resume[] = resumesResp?.data ?? [];

  const { mutate: prep, isPending, error } = usePrepInterview();

  function handleStart() {
    if (!vacancyTitle.trim() || !resumeId) return;
    prep(
      { resume_id: resumeId, vacancy_title: vacancyTitle, vacancy_text: vacancyText },
      { onSuccess: (res) => { if (res?.data?.id) onCreated(res.data.id); } },
    );
  }

  return (
    <Card>
      <div style={{ padding: '28px 24px', display: 'flex', flexDirection: 'column', gap: 18, maxWidth: 520 }}>
        <div>
          <h2 style={{ fontSize: 18, marginBottom: 4 }}>Новая сессия подготовки</h2>
          <p style={{ fontSize: 13, color: 'var(--muted)' }}>
            AI сгенерирует вопросы по вакансии и вашему резюме.
            Требуется настроенный LLM-ключ.
          </p>
        </div>

        <div className="input-wrap">
          <label className="input-label">Резюме</label>
          {loadingResumes ? (
            <Skeleton height={38} style={{ borderRadius: 8 }} />
          ) : resumes.length === 0 ? (
            <p style={{ fontSize: 13, color: 'var(--muted)' }}>
              Нет резюме. Добавьте резюме в разделе «Резюме».
            </p>
          ) : (
            <select
              className="input"
              value={resumeId}
              onChange={(e) => setResumeId(e.target.value)}
            >
              <option value="">Выберите резюме...</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.title}
                </option>
              ))}
            </select>
          )}
        </div>

        <div className="input-wrap">
          <label className="input-label">Название вакансии</label>
          <input
            className="input"
            placeholder="Senior Python Developer"
            value={vacancyTitle}
            onChange={(e) => setVacancyTitle(e.target.value)}
          />
        </div>

        <div className="input-wrap">
          <label className="input-label">Текст вакансии</label>
          <textarea
            className="input"
            style={{ minHeight: 120 }}
            placeholder="Вставьте описание вакансии..."
            value={vacancyText}
            onChange={(e) => setVacancyText(e.target.value)}
          />
        </div>

        {error && (
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, color: 'var(--danger)', fontSize: 13 }}>
            <Warning size={16} weight="fill" />
            Ошибка запуска - убедитесь, что настроен LLM-ключ в разделе «Источники».
          </div>
        )}

        <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
          <button
            className="btn btn-primary"
            onClick={handleStart}
            disabled={isPending || !vacancyTitle.trim() || !resumeId}
          >
            <Lightning size={15} weight="bold" />
            {isPending ? 'Генерирую вопросы...' : 'Начать подготовку'}
          </button>
        </div>
      </div>
    </Card>
  );
}

// ─── Question answer panel ─────────────────────────────────────────────────────

function QuestionPanel({
  question,
  index,
  total,
  sessionId,
  onNext,
}: {
  question: InterviewQuestion;
  index: number;
  total: number;
  sessionId: string;
  onNext: () => void;
}) {
  const [answer, setAnswer] = useState('');
  const [feedbackText, setFeedbackText] = useState<string | null>(null);
  const { mutate: submitFeedback, isPending, error: feedbackError } = useSubmitFeedback(sessionId);

  function handleSubmit() {
    if (!answer.trim()) return;
    submitFeedback(
      { question: question.question, answer },
      {
        onSuccess: (res) => {
          if (res?.data?.feedback) setFeedbackText(res.data.feedback);
        },
      },
    );
  }

  return (
    <div className="card qcard" style={{ padding: '24px 28px', marginBottom: 18 }}>
      <div style={{ fontSize: 12, color: 'var(--muted)', marginBottom: 10, fontFamily: "'Geist Mono'" }}>
        Вопрос {index + 1} из {total}
      </div>
      <h2 style={{ fontSize: 17, lineHeight: 1.45, marginBottom: 20 }}>{question.question}</h2>

      {feedbackText ? (
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 14, color: 'var(--ok)', fontWeight: 600, fontSize: 13 }}>
            <CheckCircle size={16} weight="fill" />
            Разбор ответа
          </div>
          <div style={{ fontSize: 14, lineHeight: 1.65, color: 'var(--text)', whiteSpace: 'pre-wrap', marginBottom: 20 }}>
            {feedbackText}
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <button className="btn btn-primary" onClick={onNext} disabled={index + 1 >= total}>
              {index + 1 < total ? 'Следующий вопрос' : 'Завершить'}
            </button>
          </div>
        </div>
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
          {feedbackError && (
            <div style={{ fontSize: 13, color: 'var(--danger)', display: 'flex', gap: 6, alignItems: 'center' }}>
              <Warning size={14} weight="fill" />
              Ошибка получения обратной связи. Проверьте LLM-ключ.
            </div>
          )}
          <div className="ans-actions">
            <span className="sp" />
            <button
              className="btn btn-ghost btn-sm"
              onClick={onNext}
              disabled={index + 1 >= total}
            >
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
  );
}

// ─── Active session view ───────────────────────────────────────────────────────

function SessionView({ sessionId, onBack }: { sessionId: string; onBack: () => void }) {
  const { data: resp, isLoading } = useInterviewSession(sessionId);
  const [activeQIndex, setActiveQIndex] = useState(0);

  const session = resp?.data ?? null;
  const questions = session?.questions ?? [];

  if (isLoading) {
    return (
      <Card>
        <div style={{ padding: 24, display: 'flex', flexDirection: 'column', gap: 12 }}>
          {[0, 1, 2, 3].map((i) => <Skeleton key={i} height={14} width="80%" />)}
        </div>
      </Card>
    );
  }

  if (!session) {
    return (
      <Empty
        title="Сессия не найдена"
        description="Попробуйте создать новую сессию."
        icon={<ChatCircle size={26} weight="duotone" />}
      />
    );
  }

  if (questions.length === 0) {
    return (
      <Empty
        title="Нет вопросов"
        description="Сессия пуста. Попробуйте создать новую сессию."
        icon={<ChatCircle size={26} weight="duotone" />}
      />
    );
  }

  const currentQ = questions[activeQIndex];

  return (
    <>
      <PageHeader
        crumb={session.vacancy_title}
        title="Подготовка к интервью"
        sub={`${questions.length} вопросов`}
        actions={
          <button className="btn btn-ghost btn-sm" onClick={onBack}>
            <ArrowLeft size={15} weight="bold" />
            Назад
          </button>
        }
      />

      <div className="iv-layout">
        <aside className="card qlist">
          <h3>Вопросы</h3>
          <div className="meta">{activeQIndex} из {questions.length} пройдено</div>
          {questions.map((q, i) => (
            <div
              key={q.id ?? i}
              className={`qi${i === activeQIndex ? ' act' : ''}`}
              style={{ cursor: 'pointer' }}
              onClick={() => setActiveQIndex(i)}
            >
              <span className="qn">{i + 1}</span>
              <div className="qx">{q.question}</div>
            </div>
          ))}
        </aside>

        {currentQ && (
          <QuestionPanel
            key={`${sessionId}-${activeQIndex}`}
            question={currentQ}
            index={activeQIndex}
            total={questions.length}
            sessionId={sessionId}
            onNext={() => {
              if (activeQIndex < questions.length - 1) setActiveQIndex((i) => i + 1);
            }}
          />
        )}
      </div>
    </>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function InterviewPage() {
  const [activeSession, setActiveSession] = useState<string | null>(null);

  if (activeSession) {
    return <SessionView sessionId={activeSession} onBack={() => setActiveSession(null)} />;
  }

  return (
    <>
      <PageHeader
        crumb="Работа"
        title="Подготовка к интервью"
        sub="AI-тренажёр на базе вакансии"
      />
      <SessionList onSelect={(id) => setActiveSession(id)} />
      <PrepForm onCreated={(id) => setActiveSession(id)} />
    </>
  );
}
