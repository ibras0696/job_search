import { useState, useRef, useEffect, useCallback } from 'react';
import {
  Trash,
  PaperPlaneTilt,
  Plus,
  Robot,
  Spinner,
  FileText,
  PencilSimple,
  Check,
  X,
  Warning,
  CheckCircle,
  MagnifyingGlass,
} from '@phosphor-icons/react';
import { Card, Empty, Skeleton } from '@/components/ui';
import { PageHeader } from '@/components/PageHeader';
import { useAuth } from '@/contexts/AuthContext';
import {
  useConversations,
  useConversation,
  useCreateConversation,
  useUpdateConversation,
  useSendMessage,
  useDeleteConversation,
} from '@/lib/hooks/useChat';
import type { ChatMessage, ChatConversationSummary } from '@/lib/api/chat';
import { useCredentials } from '@/lib/hooks/useCredentials';
import { useResumes } from '@/lib/hooks/useResumes';
import { useVacancyInsights } from '@/lib/hooks/useAiInsights';
import type { VacancyInsightsResult } from '@/lib/api/aiInsights';
import type { Resume } from '@/lib/api/resumes';

// ChatPage - wired to live backend:
// GET /chat/conversations, POST /chat/conversations {title, resume_id?},
// PATCH /chat/conversations/{id}, GET /chat/conversations/{id},
// POST /chat/conversations/{id}/messages {content},
// DELETE /chat/conversations/{id}.
// Platform chips wired to GET /credentials (kind === 'source').

// ─── Suggestion chips ────────────────────────────────────────────────────────

function getSuggestions(hasResume: boolean): string[] {
  if (hasResume) {
    return [
      'Что улучшить в резюме?',
      'Выдели слабые стороны',
      'Напиши профессиональную цель',
      'Оцени мои шансы',
    ];
  }
  return [
    'Подбери под мой опыт',
    'С чего начать поиск?',
    'Как составить резюме?',
    'Сравни топ-3 по зарплате',
  ];
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

function initials(name: string | null): string {
  if (!name) return 'ИА';
  return name
    .split(' ')
    .map((p) => p[0] ?? '')
    .join('')
    .slice(0, 2)
    .toUpperCase();
}

// ─── Message bubble ──────────────────────────────────────────────────────────

function MessageBubble({ msg, userInitials }: { msg: ChatMessage; userInitials: string }) {
  const isMe = msg.role === 'user';
  return (
    <div className={`ch-msg ${isMe ? 'ch-msg-me' : 'ch-msg-ai'}`}>
      <div className="ch-mav">
        {isMe ? (
          <span className="ch-av-user">{userInitials}</span>
        ) : (
          <Robot size={17} weight="bold" />
        )}
      </div>
      <div className="ch-bub">
        {msg.content}
      </div>
    </div>
  );
}

// ─── Thinking indicator ──────────────────────────────────────────────────────

function ThinkingBubble() {
  return (
    <div className="ch-msg ch-msg-ai">
      <div className="ch-mav">
        <Robot size={17} weight="bold" />
      </div>
      <div className="ch-bub ch-bub-thinking">
        <span className="ch-spin" />
        Думаю...
      </div>
    </div>
  );
}

// ─── New conversation modal ───────────────────────────────────────────────────

interface NewConvModalProps {
  isOpen: boolean;
  onClose: () => void;
  onCreate: (title: string, resumeId: string | null) => void;
  isCreating: boolean;
  resumes: Resume[];
}

function NewConvModal({ isOpen, onClose, onCreate, isCreating, resumes }: NewConvModalProps) {
  const [title, setTitle] = useState('');
  const [resumeId, setResumeId] = useState<string>('');

  useEffect(() => {
    if (isOpen) {
      setTitle('');
      setResumeId('');
    }
  }, [isOpen]);

  if (!isOpen) return null;

  function handleCreate() {
    onCreate(title.trim() || 'Новый диалог', resumeId || null);
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === 'Escape') onClose();
  }

  return (
    <div
      className="ch-modal-overlay"
      onClick={onClose}
      onKeyDown={handleKeyDown}
      role="dialog"
      aria-modal="true"
    >
      <div
        className="ch-modal"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="ch-modal-head">
          <span className="ch-modal-title">Новый диалог</span>
          <button className="ch-icon-btn" onClick={onClose} aria-label="Закрыть">
            <X size={16} />
          </button>
        </div>
        <div className="ch-modal-body">
          <label className="ch-modal-label">
            Название (необязательно)
          </label>
          <input
            className="input"
            type="text"
            placeholder="Новый диалог"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter') handleCreate(); }}
            autoFocus
          />
          {resumes.length > 0 && (
            <>
              <label className="ch-modal-label" style={{ marginTop: 12 }}>
                Прикрепить резюме (необязательно)
              </label>
              <select
                className="input"
                value={resumeId}
                onChange={(e) => setResumeId(e.target.value)}
              >
                <option value="">Без резюме</option>
                {resumes.map((r) => (
                  <option key={r.id} value={r.id}>{r.title}</option>
                ))}
              </select>
            </>
          )}
        </div>
        <div className="ch-modal-foot">
          <button className="btn btn-sm" onClick={onClose} disabled={isCreating}>
            Отмена
          </button>
          <button className="btn btn-sm btn-primary" onClick={handleCreate} disabled={isCreating}>
            {isCreating ? <Spinner size={13} className="ch-spin-ico" /> : null}
            Создать
          </button>
        </div>
      </div>
    </div>
  );
}

// ─── Conversation list sidebar ────────────────────────────────────────────────

interface ConvListProps {
  activeId: string | null;
  onSelect: (id: string) => void;
  onCreate: () => void;
  onDelete: (id: string) => void;
  onRename: (id: string, newTitle: string) => void;
  isCreating: boolean;
}

function ConvList({ activeId, onSelect, onCreate, onDelete, onRename, isCreating }: ConvListProps) {
  const { data: resp, isLoading } = useConversations();
  const convs = (resp?.data ?? []) as ChatConversationSummary[];

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editingTitle, setEditingTitle] = useState('');

  function startEdit(c: ChatConversationSummary, e: React.MouseEvent) {
    e.stopPropagation();
    setEditingId(c.id);
    setEditingTitle(c.title || 'Диалог');
  }

  function commitEdit(id: string) {
    const t = editingTitle.trim();
    if (t) onRename(id, t);
    setEditingId(null);
  }

  function cancelEdit() {
    setEditingId(null);
  }

  return (
    <div className="ch-sidebar">
      <div className="ch-sidebar-head">
        <span className="ch-sidebar-title mono">Диалоги</span>
        <button
          className="ch-new-btn"
          onClick={onCreate}
          disabled={isCreating}
          aria-label="Новый диалог"
        >
          {isCreating ? <Spinner size={14} className="ch-spin-ico" /> : <Plus size={14} weight="bold" />}
        </button>
      </div>
      <div className="ch-conv-list">
        {isLoading ? (
          <>
            <Skeleton height={40} style={{ margin: '4px 0', borderRadius: 10 }} />
            <Skeleton height={40} style={{ margin: '4px 0', borderRadius: 10 }} />
            <Skeleton height={40} style={{ margin: '4px 0', borderRadius: 10 }} />
          </>
        ) : convs.length === 0 ? (
          <div className="ch-conv-empty">Нет диалогов</div>
        ) : (
          convs.map((c) => (
            <div
              key={c.id}
              className={`ch-conv-item ${c.id === activeId ? 'on' : ''}`}
              onClick={() => { if (editingId !== c.id) onSelect(c.id); }}
            >
              {editingId === c.id ? (
                <input
                  className="ch-conv-edit-input"
                  value={editingTitle}
                  autoFocus
                  onChange={(e) => setEditingTitle(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') commitEdit(c.id);
                    if (e.key === 'Escape') cancelEdit();
                    e.stopPropagation();
                  }}
                  onClick={(e) => e.stopPropagation()}
                />
              ) : (
                <span
                  className="ch-conv-title"
                  onDoubleClick={(e) => startEdit(c, e)}
                  title="Двойной клик для переименования"
                >
                  {c.title || 'Диалог'}
                </span>
              )}
              <div className="ch-conv-actions">
                {editingId === c.id ? (
                  <>
                    <button
                      className="ch-icon-btn"
                      onClick={(e) => { e.stopPropagation(); commitEdit(c.id); }}
                      aria-label="Сохранить"
                    >
                      <Check size={12} />
                    </button>
                    <button
                      className="ch-icon-btn"
                      onClick={(e) => { e.stopPropagation(); cancelEdit(); }}
                      aria-label="Отмена"
                    >
                      <X size={12} />
                    </button>
                  </>
                ) : (
                  <>
                    {c.resume_id && (
                      <FileText size={12} className="ch-resume-dot" />
                    )}
                    <button
                      className="ch-icon-btn"
                      onClick={(e) => startEdit(c, e)}
                      aria-label="Переименовать"
                    >
                      <PencilSimple size={12} />
                    </button>
                    <button
                      className="ch-del-btn"
                      onClick={(e) => { e.stopPropagation(); onDelete(c.id); }}
                      aria-label="Удалить диалог"
                    >
                      <Trash size={13} />
                    </button>
                  </>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

// ─── Platform selector ────────────────────────────────────────────────────────

function PlatformChips({
  active,
  onToggle,
}: {
  active: string[];
  onToggle: (p: string) => void;
}) {
  const { data: credsResp, isLoading } = useCredentials();
  const sources = (credsResp?.data ?? []).filter((c) => c.kind === 'source');

  if (isLoading) {
    return (
      <div className="ch-plat">
        <span className="ch-plat-lb mono">площадки</span>
        <span className="ch-chip" style={{ opacity: 0.4 }}>...</span>
      </div>
    );
  }

  if (sources.length === 0) {
    return (
      <div className="ch-plat">
        <span className="ch-plat-lb mono">площадки</span>
        <span className="ch-plat-hint">Нет подключенных источников</span>
      </div>
    );
  }

  return (
    <div className="ch-plat">
      <span className="ch-plat-lb mono">площадки</span>
      {sources.map((cred) => (
        <button
          key={cred.id}
          className={`ch-chip ${active.includes(cred.provider) ? 'on' : ''}`}
          onClick={() => onToggle(cred.provider)}
        >
          {cred.provider}
        </button>
      ))}
    </div>
  );
}

// ─── Vacancy insights panel ───────────────────────────────────────────────────

interface VacancyPanelProps {
  resumeId: string | null;
  onClose: () => void;
  onSendToChat: (text: string) => void;
}

function VacancyPanel({ resumeId, onClose, onSendToChat }: VacancyPanelProps) {
  const [vacancyTitle, setVacancyTitle] = useState('');
  const [vacancyText, setVacancyText] = useState('');
  const [useResume, setUseResume] = useState(true);
  const [result, setResult] = useState<VacancyInsightsResult | null>(null);

  const { mutate: analyze, isPending } = useVacancyInsights();

  function handleAnalyze() {
    if (!vacancyText.trim()) return;
    analyze(
      {
        vacancy_title: vacancyTitle.trim() || 'Без названия',
        vacancy_text: vacancyText.trim(),
        resume_id: (resumeId && useResume) ? resumeId : undefined,
      },
      {
        onSuccess: (resp) => {
          if (resp?.data) setResult(resp.data);
        },
      },
    );
  }

  function formatForChat(r: VacancyInsightsResult): string {
    const lines: string[] = ['Анализ вакансии:'];
    if (r.key_requirements.length > 0) {
      lines.push('', 'Ключевые требования:');
      r.key_requirements.forEach((req) => lines.push(`- ${req}`));
    }
    if (r.red_flags.length > 0) {
      lines.push('', 'Красные флаги:');
      r.red_flags.forEach((f) => lines.push(`- ${f}`));
    }
    if (r.culture_signals.length > 0) {
      lines.push('', 'Сигналы культуры:');
      r.culture_signals.forEach((s) => lines.push(`- ${s}`));
    }
    if (r.fit_notes) {
      lines.push('', `Соответствие: ${r.fit_notes}`);
    }
    return lines.join('\n');
  }

  return (
    <div className="ch-vacancy-panel">
      <div className="ch-vacancy-head">
        <span className="ch-vacancy-title mono">
          <MagnifyingGlass size={14} weight="bold" style={{ marginRight: 6 }} />
          Анализ вакансии
        </span>
        <button className="ch-icon-btn" onClick={onClose} aria-label="Закрыть">
          <X size={15} />
        </button>
      </div>

      {!result ? (
        <div className="ch-vacancy-form">
          <input
            className="input"
            type="text"
            placeholder="Название вакансии"
            value={vacancyTitle}
            onChange={(e) => setVacancyTitle(e.target.value)}
          />
          <textarea
            className="input ch-vacancy-ta"
            placeholder="Вставьте текст вакансии..."
            value={vacancyText}
            onChange={(e) => setVacancyText(e.target.value)}
            rows={4}
          />
          {resumeId && (
            <label className="ch-vacancy-check">
              <input
                type="checkbox"
                checked={useResume}
                onChange={(e) => setUseResume(e.target.checked)}
              />
              Учесть моё резюме
            </label>
          )}
          <button
            className="btn btn-sm btn-primary"
            onClick={handleAnalyze}
            disabled={isPending || !vacancyText.trim()}
          >
            {isPending
              ? <><Spinner size={13} className="ch-spin-ico" /> Анализирую...</>
              : 'Анализировать'}
          </button>
        </div>
      ) : (
        <div className="ch-vacancy-result">
          {result.key_requirements.length > 0 && (
            <div className="ch-insight-section">
              <span className="ch-insight-label">Требования</span>
              <div className="ch-chips-row">
                {result.key_requirements.map((r, i) => (
                  <span key={i} className="ch-insight-chip ch-chip-green">
                    <CheckCircle size={11} weight="fill" />
                    {r}
                  </span>
                ))}
              </div>
            </div>
          )}
          {result.red_flags.length > 0 && (
            <div className="ch-insight-section">
              <span className="ch-insight-label">Красные флаги</span>
              <div className="ch-chips-row">
                {result.red_flags.map((f, i) => (
                  <span key={i} className="ch-insight-chip ch-chip-red">
                    <Warning size={11} weight="fill" />
                    {f}
                  </span>
                ))}
              </div>
            </div>
          )}
          {result.culture_signals.length > 0 && (
            <div className="ch-insight-section">
              <span className="ch-insight-label">Культура</span>
              <div className="ch-chips-row">
                {result.culture_signals.map((s, i) => (
                  <span key={i} className="ch-insight-chip ch-chip-neutral">
                    {s}
                  </span>
                ))}
              </div>
            </div>
          )}
          {result.fit_notes && (
            <div className="ch-insight-section">
              <span className="ch-insight-label">Соответствие</span>
              <p className="ch-insight-text">{result.fit_notes}</p>
            </div>
          )}
          <div className="ch-vacancy-foot">
            <button
              className="btn btn-sm"
              onClick={() => setResult(null)}
            >
              Новый анализ
            </button>
            <button
              className="btn btn-sm btn-primary"
              onClick={() => { onSendToChat(formatForChat(result)); onClose(); }}
            >
              Отправить в чат
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

// ─── Message feed ─────────────────────────────────────────────────────────────

interface FeedProps {
  conversationId: string | null;
  userInitials: string;
  isPending: boolean;
}

function MessageFeed({ conversationId, userInitials, isPending }: FeedProps) {
  const { data: resp, isLoading } = useConversation(conversationId);
  const detail = resp?.data ?? null;
  const feedRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (feedRef.current) {
      feedRef.current.scrollTop = feedRef.current.scrollHeight;
    }
  }, [detail, isPending]);

  if (!conversationId) {
    return (
      <div className="ch-feed ch-feed-empty">
        <Empty
          title="Начните диалог"
          description="Выберите существующий диалог или создайте новый, чтобы начать."
        />
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="ch-feed">
        <Skeleton height={60} style={{ borderRadius: 14, marginBottom: 14 }} />
        <Skeleton height={80} style={{ borderRadius: 14, marginBottom: 14 }} />
        <Skeleton height={50} style={{ borderRadius: 14 }} />
      </div>
    );
  }

  const messages = detail?.messages ?? [];

  return (
    <div className="ch-feed" ref={feedRef}>
      {messages.length === 0 && !isPending ? (
        <div className="ch-feed-hint">Отправьте первое сообщение ассистенту.</div>
      ) : (
        messages.map((m) => (
          <MessageBubble key={m.id} msg={m} userInitials={userInitials} />
        ))
      )}
      {isPending && <ThinkingBubble />}
    </div>
  );
}

// ─── Composer ────────────────────────────────────────────────────────────────

interface ComposerProps {
  onSend: (text: string) => void;
  disabled: boolean;
  hasResume: boolean;
  externalText?: string;
  onExternalTextConsumed?: () => void;
  conversationId: string | null;
  conversationResumeId: string | null;
}

function Composer({
  onSend,
  disabled,
  hasResume,
  externalText,
  onExternalTextConsumed,
  conversationId,
  conversationResumeId,
}: ComposerProps) {
  const [text, setText] = useState('');
  const [showVacancy, setShowVacancy] = useState(false);
  const taRef = useRef<HTMLTextAreaElement>(null);
  const suggestions = getSuggestions(hasResume);

  useEffect(() => {
    if (externalText) {
      setText(externalText);
      onExternalTextConsumed?.();
      taRef.current?.focus();
    }
  }, [externalText, onExternalTextConsumed]);

  function submit() {
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setText('');
    if (taRef.current) taRef.current.style.height = 'auto';
  }

  function handleKey(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  }

  function handleInput(e: React.ChangeEvent<HTMLTextAreaElement>) {
    setText(e.target.value);
    const ta = taRef.current;
    if (ta) {
      ta.style.height = 'auto';
      ta.style.height = `${Math.min(ta.scrollHeight, 120)}px`;
    }
  }

  function handleSendFromPanel(chatText: string) {
    setText(chatText);
    setShowVacancy(false);
  }

  return (
    <div className="ch-comp">
      {showVacancy && conversationId && (
        <VacancyPanel
          resumeId={conversationResumeId}
          onClose={() => setShowVacancy(false)}
          onSendToChat={handleSendFromPanel}
        />
      )}
      <div className="ch-sugs">
        {suggestions.map((s) => (
          <button key={s} className="ch-sug" onClick={() => onSend(s)} disabled={disabled}>
            {s}
          </button>
        ))}
        {conversationId && (
          <button
            className={`ch-sug ch-sug-analysis ${showVacancy ? 'on' : ''}`}
            onClick={() => setShowVacancy((v) => !v)}
            title="Анализ вакансии"
          >
            <MagnifyingGlass size={12} weight="bold" />
            Анализ вакансии
          </button>
        )}
      </div>
      <div className="ch-ibox">
        <textarea
          ref={taRef}
          className="ch-ta"
          rows={1}
          placeholder="Спроси про вакансии, резюме или отклики"
          value={text}
          onChange={handleInput}
          onKeyDown={handleKey}
          disabled={disabled}
        />
        <button
          className="ch-send"
          onClick={submit}
          disabled={!text.trim() || disabled}
          aria-label="Отправить"
        >
          <PaperPlaneTilt size={17} weight="bold" />
        </button>
      </div>
    </div>
  );
}

// ─── Chat header with resume badge ───────────────────────────────────────────

interface ChatHeaderProps {
  conversation: ChatConversationSummary | null;
  resumes: Resume[];
}

function ChatHeader({ conversation, resumes }: ChatHeaderProps) {
  if (!conversation) return null;

  const attachedResume = conversation.resume_id
    ? resumes.find((r) => r.id === conversation.resume_id)
    : null;

  return (
    <div className="ch-conv-header">
      <span className="ch-conv-header-title">{conversation.title || 'Диалог'}</span>
      {attachedResume && (
        <span className="ch-resume-badge">
          <FileText size={12} weight="fill" />
          {attachedResume.title}
        </span>
      )}
      {conversation.resume_id && !attachedResume && (
        <span className="ch-resume-badge">
          <FileText size={12} weight="fill" />
          Резюме подключено
        </span>
      )}
    </div>
  );
}

// ─── Root page ────────────────────────────────────────────────────────────────

export function ChatPage() {
  const { user } = useAuth();
  const [activeId, setActiveId] = useState<string | null>(null);
  const [activePlatforms, setActivePlatforms] = useState<string[]>([]);
  const [showNewModal, setShowNewModal] = useState(false);
  const [pendingChatText, setPendingChatText] = useState<string | undefined>(undefined);

  const { mutate: createConv, isPending: isCreating } = useCreateConversation();
  const { mutate: updateConv } = useUpdateConversation();
  const { mutate: sendMsg, isPending: isSending } = useSendMessage(activeId);
  const { mutate: deleteConv } = useDeleteConversation();
  const { data: resumes = [] } = useResumes();
  const { data: convsResp } = useConversations();

  const convs = (convsResp?.data ?? []) as ChatConversationSummary[];
  const activeConv = convs.find((c) => c.id === activeId) ?? null;
  const hasResume = activeConv?.resume_id != null;

  const userInit = initials(user?.displayName ?? null);

  function handleOpenCreate() {
    setShowNewModal(true);
  }

  function handleCreate(title: string, resumeId: string | null) {
    const payload = resumeId
      ? { title, resume_id: resumeId }
      : { title };
    createConv(payload, {
      onSuccess: (resp) => {
        if (resp?.data) setActiveId(resp.data.id);
        setShowNewModal(false);
      },
    });
  }

  function handleDelete(id: string) {
    deleteConv(id, {
      onSuccess: () => { if (activeId === id) setActiveId(null); },
    });
  }

  function handleRename(id: string, newTitle: string) {
    updateConv({ id, data: { title: newTitle } });
  }

  function togglePlatform(p: string) {
    setActivePlatforms((prev) =>
      prev.includes(p) ? prev.filter((x) => x !== p) : [...prev, p],
    );
  }

  const handleSend = useCallback(
    (text: string) => {
      if (!activeId) {
        createConv(
          { title: text.slice(0, 60) },
          {
            onSuccess: (resp) => {
              const newId = resp?.data?.id ?? null;
              if (newId) setActiveId(newId);
            },
          },
        );
        return;
      }
      sendMsg({ content: text });
    },
    [activeId, createConv, sendMsg],
  );

  const pageActions = (
    <div className="ch-header-right">
      <PlatformChips active={activePlatforms} onToggle={togglePlatform} />
    </div>
  );

  return (
    <>
      <PageHeader
        crumb="Кабинет"
        title="AI-ассистент"
        sub="подбор под резюме, действия"
        actions={pageActions}
      />

      <NewConvModal
        isOpen={showNewModal}
        onClose={() => setShowNewModal(false)}
        onCreate={handleCreate}
        isCreating={isCreating}
        resumes={resumes}
      />

      <Card style={{ display: 'flex', overflow: 'hidden', height: 'calc(100vh - 160px)' }}>
        <ConvList
          activeId={activeId}
          onSelect={setActiveId}
          onCreate={handleOpenCreate}
          onDelete={handleDelete}
          onRename={handleRename}
          isCreating={isCreating}
        />
        <div className="ch-main">
          <ChatHeader conversation={activeConv} resumes={resumes} />
          <MessageFeed
            conversationId={activeId}
            userInitials={userInit}
            isPending={isSending}
          />
          <Composer
            onSend={handleSend}
            disabled={isSending}
            hasResume={hasResume}
            externalText={pendingChatText}
            onExternalTextConsumed={() => setPendingChatText(undefined)}
            conversationId={activeId}
            conversationResumeId={activeConv?.resume_id ?? null}
          />
        </div>
      </Card>
    </>
  );
}
