import { useState } from 'react';
import { PageHeader } from '@/components/PageHeader';
import { Card, Skeleton } from '@/components/ui';
import {
  useResumes,
  useCreateResume,
  useUpdateResume,
  useDeleteResume,
  useAnalyzeResume,
} from '@/lib/hooks/useResumes';
import type { Resume } from '@/lib/api/resumes';

// ResumesPage -- wired to real endpoints per API_CONTRACT.md.
// GET /api/v1/resumes, POST /api/v1/resumes, PATCH /api/v1/resumes/{id},
// DELETE /api/v1/resumes/{id}, POST /api/v1/resumes/{id}/analyze.
// Note: the parsed contacts/skills/experience editor is MOCK-MOCK because no
// endpoint returns structured parsed fields -- the API only stores raw_text/file_ref.

// ─── Icon helpers ─────────────────────────────────────────────────────────────

function IconPlus() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <path d="M12 5v14M5 12h14" />
    </svg>
  );
}

function IconTrash() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6" />
    </svg>
  );
}

function IconBolt() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M13 3L4 14h7l-1 7 10-12h-7l0-6Z" />
    </svg>
  );
}

function IconStar() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round">
      <path d="M12 2l3 7h7l-5.5 4 2 7L12 16l-6.5 4 2-7L2 9h7l3-7Z" />
    </svg>
  );
}

function IconEdit() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" />
      <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5Z" />
    </svg>
  );
}

function IconX() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
      <path d="M6 6l12 12M18 6L6 18" />
    </svg>
  );
}

function IconDoc() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z" />
      <polyline points="14,2 14,8 20,8" />
      <line x1="8" y1="13" x2="16" y2="13" />
      <line x1="8" y1="17" x2="12" y2="17" />
    </svg>
  );
}

// ─── Empty state ──────────────────────────────────────────────────────────────

function EmptyState({ onAdd }: { onAdd: () => void }) {
  return (
    <div style={{
      display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
      gap: 16, padding: '72px 24px', textAlign: 'center',
    }}>
      <span style={{ width: 48, height: 48, color: 'var(--muted)', opacity: 0.5 }}>
        <IconDoc />
      </span>
      <div>
        <div style={{ fontWeight: 600, fontSize: 16, marginBottom: 6 }}>Нет резюме</div>
        <div style={{ color: 'var(--muted)', fontSize: 14 }}>
          Добавьте резюме как текст или загрузите файл, чтобы начать откликаться.
        </div>
      </div>
      <button className="btn btn-primary" onClick={onAdd}>
        <IconPlus />
        Добавить резюме
      </button>
    </div>
  );
}

// ─── Create modal ─────────────────────────────────────────────────────────────

function CreateModal({ onClose }: { onClose: () => void }) {
  const createResume = useCreateResume();
  const [title, setTitle] = useState('');
  const [rawText, setRawText] = useState('');
  const [error, setError] = useState('');

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError('');
    if (!title.trim()) { setError('Укажите название'); return; }
    try {
      await createResume.mutateAsync({
        title: title.trim(),
        source_kind: 'text',
        raw_text: rawText,
        is_default: false,
      });
      onClose();
    } catch {
      setError('Не удалось создать резюме. Попробуйте ещё раз.');
    }
  }

  return (
    <div
      style={{
        position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.45)', zIndex: 100,
        display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 24,
      }}
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div style={{ background: 'var(--surface)', borderRadius: 12, padding: 28, width: '100%', maxWidth: 540 }}>
        <div style={{ display: 'flex', alignItems: 'center', marginBottom: 20 }}>
          <h2 style={{ flex: 1, fontSize: 17, fontWeight: 700 }}>Новое резюме</h2>
          <button className="btn btn-ghost btn-sm" onClick={onClose}><IconX /></button>
        </div>
        <form onSubmit={handleSubmit}>
          <div className="input-wrap" style={{ marginBottom: 14 }}>
            <label className="input-label">Название</label>
            <input
              className="input"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="напр. Backend Engineer"
              autoFocus
            />
          </div>
          <div className="input-wrap" style={{ marginBottom: 14 }}>
            <label className="input-label">Текст резюме</label>
            <textarea
              className="input"
              rows={8}
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              placeholder="Вставьте текст вашего резюме..."
              style={{ resize: 'vertical', fontFamily: 'inherit' }}
            />
          </div>
          {error && (
            <div style={{ color: 'var(--danger)', fontSize: 13, marginBottom: 12 }}>{error}</div>
          )}
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button type="button" className="btn btn-ghost" onClick={onClose}>Отмена</button>
            <button type="submit" className="btn btn-primary" disabled={createResume.isPending}>
              {createResume.isPending ? 'Создание...' : 'Создать'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

// ─── Edit modal ────────────────────────────────────────────────────────────────

function EditModal({ resume, onClose }: { resume: Resume; onClose: () => void }) {
  const updateResume = useUpdateResume();
  const [title, setTitle] = useState(resume.title);
  const [rawText, setRawText] = useState(resume.raw_text ?? '');
  const [error, setError] = useState('');

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError('');
    if (!title.trim()) { setError('Укажите название'); return; }
    try {
      await updateResume.mutateAsync({
        id: resume.id,
        data: { title: title.trim(), raw_text: rawText },
      });
      onClose();
    } catch {
      setError('Не удалось сохранить. Попробуйте ещё раз.');
    }
  }

  return (
    <div
      style={{
        position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.45)', zIndex: 100,
        display: 'flex', alignItems: 'center', justifyContent: 'center', padding: 24,
      }}
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div style={{ background: 'var(--surface)', borderRadius: 12, padding: 28, width: '100%', maxWidth: 540 }}>
        <div style={{ display: 'flex', alignItems: 'center', marginBottom: 20 }}>
          <h2 style={{ flex: 1, fontSize: 17, fontWeight: 700 }}>Редактировать резюме</h2>
          <button className="btn btn-ghost btn-sm" onClick={onClose}><IconX /></button>
        </div>
        <form onSubmit={handleSubmit}>
          <div className="input-wrap" style={{ marginBottom: 14 }}>
            <label className="input-label">Название</label>
            <input
              className="input"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </div>
          <div className="input-wrap" style={{ marginBottom: 14 }}>
            <label className="input-label">Текст резюме</label>
            <textarea
              className="input"
              rows={8}
              value={rawText}
              onChange={(e) => setRawText(e.target.value)}
              placeholder="Текст резюме..."
              style={{ resize: 'vertical', fontFamily: 'inherit' }}
            />
          </div>
          {error && (
            <div style={{ color: 'var(--danger)', fontSize: 13, marginBottom: 12 }}>{error}</div>
          )}
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button type="button" className="btn btn-ghost" onClick={onClose}>Отмена</button>
            <button type="submit" className="btn btn-primary" disabled={updateResume.isPending}>
              {updateResume.isPending ? 'Сохранение...' : 'Сохранить'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

// ─── Analysis result block ────────────────────────────────────────────────────

interface AnalysisResult {
  id: string;
  model: string;
  fields: Record<string, unknown>;
}

function AnalysisBlock({ analysis, onDismiss }: { analysis: AnalysisResult; onDismiss: () => void }) {
  const entries = Object.entries(analysis.fields);
  return (
    <div className="ai-block" style={{ marginTop: 16 }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 12 }}>
        <span className="ai-tag">
          <span className="sp"><IconBolt /></span>
          AI-анализ ({analysis.model})
        </span>
        <button className="btn btn-ghost btn-sm" onClick={onDismiss}><IconX /></button>
      </div>
      {entries.length === 0 ? (
        <div style={{ color: 'var(--muted)', fontSize: 13 }}>Анализ не вернул полей.</div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          {entries.map(([key, val]) => (
            <div key={key} style={{ fontSize: 13 }}>
              <span style={{ fontWeight: 600, textTransform: 'capitalize' }}>{key}:</span>{' '}
              <span style={{ color: 'var(--muted)' }}>{typeof val === 'string' ? val : JSON.stringify(val)}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ─── Resume card ──────────────────────────────────────────────────────────────

function ResumeCard({ resume }: { resume: Resume }) {
  const updateResume = useUpdateResume();
  const deleteResume = useDeleteResume();
  const analyzeResume = useAnalyzeResume();

  const [showEdit, setShowEdit] = useState(false);
  const [analysis, setAnalysis] = useState<AnalysisResult | null>(null);
  const [analyzeError, setAnalyzeError] = useState('');
  const [confirmDelete, setConfirmDelete] = useState(false);

  async function handleSetDefault() {
    await updateResume.mutateAsync({ id: resume.id, data: { is_default: true } });
  }

  async function handleDelete() {
    await deleteResume.mutateAsync(resume.id);
  }

  async function handleAnalyze() {
    setAnalyzeError('');
    setAnalysis(null);
    try {
      const result = await analyzeResume.mutateAsync(resume.id);
      if (result) setAnalysis(result);
    } catch (err: unknown) {
      const axiosErr = err as { response?: { status?: number } };
      if (axiosErr?.response?.status === 402) {
        setAnalyzeError('Нужен AI-ключ. Добавьте LLM-провайдер в разделе "Источники".');
      } else if (axiosErr?.response?.status === 400) {
        setAnalyzeError('Нет текста для анализа. Добавьте raw_text в резюме.');
      } else {
        setAnalyzeError('Ошибка анализа. Попробуйте ещё раз.');
      }
    }
  }

  const kindLabel = resume.source_kind === 'upload' ? 'Загружен' : 'Текст';

  return (
    <Card className="ed-card" style={{ position: 'relative' }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', gap: 12 }}>
        <span style={{ width: 40, height: 40, flexShrink: 0, color: 'var(--accent)', opacity: 0.7 }}>
          <IconDoc />
        </span>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap', marginBottom: 4 }}>
            <h3 style={{ fontSize: 15, fontWeight: 700, margin: 0 }}>{resume.title}</h3>
            {resume.is_default && (
              <span style={{
                display: 'inline-flex', alignItems: 'center', gap: 4,
                fontSize: 11, fontWeight: 600, color: 'var(--accent)',
                background: 'var(--accent-10,rgba(47,107,255,0.1))', borderRadius: 6, padding: '2px 8px',
              }}>
                <IconStar />
                По умолчанию
              </span>
            )}
            <span style={{
              fontSize: 11, color: 'var(--muted)', background: 'var(--surface2)', borderRadius: 6, padding: '2px 8px',
            }}>
              {kindLabel}
            </span>
          </div>
          {resume.raw_text && (
            <div style={{
              fontSize: 12.5, color: 'var(--muted)', marginTop: 2,
              overflow: 'hidden', display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical',
            }}>
              {resume.raw_text.slice(0, 200)}
            </div>
          )}
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 14, flexWrap: 'wrap' }}>
        <button
          className="btn btn-secondary btn-sm"
          onClick={() => setShowEdit(true)}
        >
          <IconEdit />
          Редактировать
        </button>
        <button
          className="btn btn-secondary btn-sm"
          onClick={handleAnalyze}
          disabled={analyzeResume.isPending}
        >
          <IconBolt />
          {analyzeResume.isPending ? 'Анализирую...' : 'AI-анализ'}
        </button>
        {!resume.is_default && (
          <button
            className="btn btn-ghost btn-sm"
            onClick={handleSetDefault}
            disabled={updateResume.isPending}
          >
            <IconStar />
            Сделать основным
          </button>
        )}
        <span style={{ flex: 1 }} />
        {confirmDelete ? (
          <>
            <span style={{ fontSize: 12.5, color: 'var(--danger)' }}>Удалить резюме?</span>
            <button
              className="btn btn-danger btn-sm"
              onClick={handleDelete}
              disabled={deleteResume.isPending}
            >
              {deleteResume.isPending ? 'Удаление...' : 'Да, удалить'}
            </button>
            <button className="btn btn-ghost btn-sm" onClick={() => setConfirmDelete(false)}>Отмена</button>
          </>
        ) : (
          <button
            className="btn btn-ghost btn-sm"
            onClick={() => setConfirmDelete(true)}
            style={{ color: 'var(--danger)' }}
          >
            <IconTrash />
          </button>
        )}
      </div>

      {analyzeError && (
        <div style={{ marginTop: 12, fontSize: 13, color: 'var(--danger)', padding: '8px 12px', background: 'rgba(220,50,50,0.08)', borderRadius: 8 }}>
          {analyzeError}
        </div>
      )}

      {analysis && <AnalysisBlock analysis={analysis} onDismiss={() => setAnalysis(null)} />}

      {showEdit && <EditModal resume={resume} onClose={() => setShowEdit(false)} />}
    </Card>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function ResumesPage() {
  const { data: resumes, isLoading } = useResumes();
  const [showCreate, setShowCreate] = useState(false);

  const list = resumes ?? [];

  const defaultResume = list.find((r) => r.is_default);
  const subTitle = list.length > 0
    ? `${list.length} резюме${defaultResume ? ` - основное: ${defaultResume.title}` : ''}`
    : undefined;

  return (
    <>
      <PageHeader
        crumb="Профиль"
        title="Резюме"
        sub={subTitle}
        actions={
          <button className="btn btn-primary" onClick={() => setShowCreate(true)}>
            <IconPlus />
            Добавить
          </button>
        }
      />

      {isLoading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {[0, 1, 2].map((i) => (
            <Card key={i} className="ed-card">
              <Skeleton height={90} />
            </Card>
          ))}
        </div>
      ) : list.length === 0 ? (
        <EmptyState onAdd={() => setShowCreate(true)} />
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {list.map((r) => (
            <ResumeCard key={r.id} resume={r} />
          ))}
        </div>
      )}

      {showCreate && <CreateModal onClose={() => setShowCreate(false)} />}
    </>
  );
}
