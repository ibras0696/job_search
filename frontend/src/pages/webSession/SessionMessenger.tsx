import { useState } from 'react';
import type { UseMutationResult, UseQueryResult } from '@tanstack/react-query';
import { ChatCircleDots, PaperPlaneTilt, Warning } from '@phosphor-icons/react';
import { Badge, Empty, Skeleton } from '@/components/ui';
import type { ApiResponse } from '@/lib/api/core/types';

// Shared chat messenger for every web-session source (hh.ru, SuperJob, …). Both
// sources return the SAME chat shapes from the backend, so one component renders
// them identically - the only per-source bit is which hooks fetch the data.

export interface ChatSummary {
  id: string;
  title: string | null;
  subtitle: string | null;
  unread_count: number;
  last_message_text: string | null;
  last_activity_time: string | null;
}

export interface ChatMessage {
  id: string;
  text: string;
  creation_time: string | null;
  author_name: string | null;
  is_own: boolean;
}

export interface ChatDetail {
  id: string;
  can_write: boolean;
  write_disabled_reason: string | null;
  messages: ChatMessage[];
}

export interface MessengerHooks {
  sourceLabel: string;
  useChats: (enabled: boolean) => UseQueryResult<ApiResponse<{ items: ChatSummary[] }>>;
  useChat: (id: string | null) => UseQueryResult<ApiResponse<ChatDetail>>;
  useSend: (id: string | null) => UseMutationResult<ApiResponse<ChatDetail>, Error, string>;
}

function ChatList({
  sourceLabel,
  chats,
  isLoading,
  activeId,
  onSelect,
}: {
  sourceLabel: string;
  chats: ChatSummary[];
  isLoading: boolean;
  activeId: string | null;
  onSelect: (id: string) => void;
}) {
  return (
    <div className="ch-sidebar">
      <div className="ch-sidebar-head">
        <span className="ch-sidebar-title mono">Чаты {sourceLabel}</span>
      </div>
      <div className="ch-conv-list">
        {isLoading ? (
          <>
            <Skeleton height={40} style={{ margin: '4px 0', borderRadius: 10 }} />
            <Skeleton height={40} style={{ margin: '4px 0', borderRadius: 10 }} />
          </>
        ) : chats.length === 0 ? (
          <div className="ch-conv-empty">Нет чатов</div>
        ) : (
          chats.map((c) => (
            <div
              key={c.id}
              className={`ch-conv-item ${c.id === activeId ? 'on' : ''}`}
              onClick={() => onSelect(c.id)}
            >
              <span className="ch-conv-title">{c.title ?? c.subtitle ?? `Чат ${c.id}`}</span>
              {c.unread_count > 0 && <Badge tone="green">{c.unread_count}</Badge>}
            </div>
          ))
        )}
      </div>
    </div>
  );
}

function ChatThread({
  sourceLabel,
  chatId,
  detail,
  isLoading,
  onSend,
  sending,
}: {
  sourceLabel: string;
  chatId: string | null;
  detail: ChatDetail | null;
  isLoading: boolean;
  onSend: (text: string, done: () => void) => void;
  sending: boolean;
}) {
  const [text, setText] = useState('');

  function submit() {
    const trimmed = text.trim();
    if (!trimmed || !chatId) return;
    onSend(trimmed, () => setText(''));
  }

  if (!chatId) {
    return (
      <div className="ch-main">
        <div className="ch-feed ch-feed-empty">
          <Empty title="Выберите чат" description={`Слева — список чатов из сессии ${sourceLabel}.`} />
        </div>
      </div>
    );
  }
  if (isLoading) {
    return (
      <div className="ch-main">
        <div className="ch-feed">
          <Skeleton height={60} style={{ borderRadius: 14, marginBottom: 14 }} />
          <Skeleton height={40} style={{ borderRadius: 14 }} />
        </div>
      </div>
    );
  }

  const messages = detail?.messages ?? [];
  const canWrite = detail?.can_write ?? false;

  return (
    <div className="ch-main">
      <div className="ch-conv-header">
        <span className="ch-conv-header-title">Чат {chatId}</span>
        {!canWrite && detail?.write_disabled_reason && (
          <span className="ch-resume-badge">
            <Warning size={12} weight="fill" />
            {detail.write_disabled_reason}
          </span>
        )}
      </div>
      <div className="ch-feed">
        {messages.length === 0 ? (
          <div className="ch-feed-hint">Сообщений пока нет.</div>
        ) : (
          messages.map((m) => (
            <div key={m.id} className={`ch-msg ${m.is_own ? 'ch-msg-me' : 'ch-msg-ai'}`}>
              <div className="ch-mav">
                {m.is_own ? <span className="ch-av-user">Я</span> : <ChatCircleDots size={17} weight="bold" />}
              </div>
              <div className="ch-bub">{m.text}</div>
            </div>
          ))
        )}
      </div>
      <div className="ch-comp">
        <div className="ch-ibox">
          <textarea
            className="ch-ta"
            rows={1}
            placeholder={canWrite ? 'Написать сообщение...' : 'Отправка недоступна в этом чате'}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                submit();
              }
            }}
            disabled={!canWrite || sending}
          />
          <button
            className="ch-send"
            onClick={submit}
            disabled={!canWrite || !text.trim() || sending}
            aria-label="Отправить"
          >
            <PaperPlaneTilt size={17} weight="bold" />
          </button>
        </div>
      </div>
    </div>
  );
}

export function SessionMessenger({ sourceLabel, useChats, useChat, useSend }: MessengerHooks) {
  const [activeChat, setActiveChat] = useState<string | null>(null);
  const chatsQ = useChats(true);
  const chatQ = useChat(activeChat);
  const send = useSend(activeChat);
  const chats = chatsQ.data?.data?.items ?? [];
  const detail = chatQ.data?.data ?? null;

  return (
    <div style={{ display: 'flex', overflow: 'hidden', height: 520 }} className="card">
      <ChatList
        sourceLabel={sourceLabel}
        chats={chats}
        isLoading={chatsQ.isLoading}
        activeId={activeChat}
        onSelect={setActiveChat}
      />
      <ChatThread
        sourceLabel={sourceLabel}
        chatId={activeChat}
        detail={detail}
        isLoading={chatQ.isLoading}
        sending={send.isPending}
        onSend={(t, done) => send.mutate(t, { onSuccess: done })}
      />
    </div>
  );
}
