import { useState, useRef, useEffect, useCallback } from 'react';
import {
  Trash,
  PaperPlaneTilt,
  Plus,
  Robot,
  Spinner,
} from '@phosphor-icons/react';
import { Card, Empty, Skeleton } from '@/components/ui';
import { PageHeader } from '@/components/PageHeader';
import { useAuth } from '@/contexts/AuthContext';
import {
  useConversations,
  useConversation,
  useCreateConversation,
  useSendMessage,
  useDeleteConversation,
} from '@/lib/hooks/useChat';
import type { ChatMessage } from '@/lib/api/chat';

// ChatPage - 1:1 with design/app/chat.html (TZ section 22).
// Real backend: POST/GET/DELETE /api/v1/chat/conversations, POST /api/v1/chat/conversations/{id}/messages.
// Platform chips (source_ids) are MOCK-MOCK until sources are wired into this context.

// MOCK-MOCK: platform chips - replace with GET /api/v1/sources when source_ids wiring is ready
const MOCK_MOCK_platforms = ['hh.ru', 'SuperJob', 'Хабр'];

// ─── Suggestion chips ───────────────────────────────────────────────────────

const SUGGESTIONS = [
  'Подбери под мой опыт',
  'Чего не хватает в резюме',
  'Сравни топ-3 по зарплате',
];

// ─── Helpers ────────────────────────────────────────────────────────────────

function initials(name: string | null): string {
  if (!name) return 'ИА';
  return name
    .split(' ')
    .map((p) => p[0] ?? '')
    .join('')
    .slice(0, 2)
    .toUpperCase();
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
}

// ─── Message bubble ─────────────────────────────────────────────────────────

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
        <div className="ch-bub-time">{formatTime(msg.created_at)}</div>
      </div>
    </div>
  );
}

// ─── Thinking indicator ─────────────────────────────────────────────────────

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

// ─── Conversation list sidebar ───────────────────────────────────────────────

interface ConvListProps {
  activeId: string | null;
  onSelect: (id: string) => void;
  onCreate: () => void;
  onDelete: (id: string) => void;
  isCreating: boolean;
}

function ConvList({ activeId, onSelect, onCreate, onDelete, isCreating }: ConvListProps) {
  const { data: resp, isLoading } = useConversations();
  const convs = resp?.data ?? [];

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
              onClick={() => onSelect(c.id)}
            >
              <span className="ch-conv-title">{c.title || 'Диалог'}</span>
              <button
                className="ch-del-btn"
                onClick={(e) => { e.stopPropagation(); onDelete(c.id); }}
                aria-label="Удалить диалог"
              >
                <Trash size={13} />
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

// ─── Platform selector ───────────────────────────────────────────────────────

function PlatformChips({
  active,
  onToggle,
}: {
  active: string[];
  onToggle: (p: string) => void;
}) {
  return (
    // MOCK-MOCK: platform list - replace with GET /api/v1/sources
    <div className="ch-plat" data-mock="MOCK-MOCK">
      <span className="ch-plat-lb mono">площадки</span>
      {MOCK_MOCK_platforms.map((p) => (
        <button
          key={p}
          className={`ch-chip ${active.includes(p) ? 'on' : ''}`}
          onClick={() => onToggle(p)}
        >
          {p}
        </button>
      ))}
    </div>
  );
}

// ─── Message feed ────────────────────────────────────────────────────────────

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

// ─── Composer ───────────────────────────────────────────────────────────────

interface ComposerProps {
  onSend: (text: string) => void;
  disabled: boolean;
  onSuggestion: (s: string) => void;
}

function Composer({ onSend, disabled, onSuggestion }: ComposerProps) {
  const [text, setText] = useState('');
  const taRef = useRef<HTMLTextAreaElement>(null);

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

  return (
    <div className="ch-comp">
      <div className="ch-sugs">
        {SUGGESTIONS.map((s) => (
          <button key={s} className="ch-sug" onClick={() => onSuggestion(s)} disabled={disabled}>
            {s}
          </button>
        ))}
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

// ─── Root page ───────────────────────────────────────────────────────────────

export function ChatPage() {
  const { user } = useAuth();
  const [activeId, setActiveId] = useState<string | null>(null);
  const [activePlatforms, setActivePlatforms] = useState<string[]>(['hh.ru', 'SuperJob']);

  const { mutate: createConv, isPending: isCreating } = useCreateConversation();
  const { mutate: sendMsg, isPending: isSending } = useSendMessage(activeId);
  const { mutate: deleteConv } = useDeleteConversation();

  const userInit = initials(user?.displayName ?? null);

  function handleCreate() {
    createConv(
      { source_ids: activePlatforms, resume_id: null },
      { onSuccess: (resp) => { if (resp?.data) setActiveId(resp.data.id); } },
    );
  }

  function handleDelete(id: string) {
    deleteConv(id, {
      onSuccess: () => { if (activeId === id) setActiveId(null); },
    });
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
          { source_ids: activePlatforms, resume_id: null },
          {
            onSuccess: (resp) => {
              const newId = resp?.data?.id ?? null;
              if (newId) {
                setActiveId(newId);
                sendMsg({ content: text });
              }
            },
          },
        );
      } else {
        sendMsg({ content: text });
      }
    },
    [activeId, activePlatforms, createConv, sendMsg],
  );

  function handleSuggestion(s: string) {
    handleSend(s);
  }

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

      <Card style={{ display: 'flex', overflow: 'hidden', height: 'calc(100vh - 160px)' }}>
        <ConvList
          activeId={activeId}
          onSelect={setActiveId}
          onCreate={handleCreate}
          onDelete={handleDelete}
          isCreating={isCreating}
        />
        <div className="ch-main">
          <MessageFeed
            conversationId={activeId}
            userInitials={userInit}
            isPending={isSending}
          />
          <Composer
            onSend={handleSend}
            onSuggestion={handleSuggestion}
            disabled={isSending}
          />
        </div>
      </Card>
    </>
  );
}
