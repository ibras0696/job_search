import { useState } from 'react';
import { PaperPlaneTilt, Warning, CheckCircle, Spinner, ChatCircleDots, ArrowClockwise, Trash } from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Card, Badge, Button, Input, Textarea, Empty, Skeleton, Modal } from '@/components/ui';
import { useCredentials } from '@/lib/hooks/useCredentials';
import {
  useImportHhSession,
  useHhResumes,
  useSelectHhResume,
  useDeleteHhResume,
  useHhChats,
  useHhChat,
  useSendHhMessage,
} from '@/lib/hooks/useHhWeb';
import type { HhChatSummary } from '@/lib/api/hhWeb';

// HhWebPage - UI for the reverse-engineered hh.ru web session (docs/research/hh_web_api.md).
// This is NOT the official OAuth source (see /sources, provider "hh") - it drives
// hh.ru's private web API via a session cookie pasted as a curl command, and
// additionally exposes chat read/send (unavailable in the official API).

function apiErrorMessage(error: unknown, fallback: string): string {
  const response = (error as { response?: { data?: { error?: { message?: string } | null } } })?.response;
  return response?.data?.error?.message ?? (error instanceof Error ? error.message : fallback);
}

// ─── Resume picker (pulled live from hh.ru, no copy-pasting a hash by hand) ───

function ResumePicker({ storedResumeId }: { storedResumeId: string }) {
  const { data: resp, isLoading, isError, refetch, isFetching } = useHhResumes(true);
  const resumes = resp?.data?.items ?? [];
  const selectResume = useSelectHhResume();
  const deleteResume = useDeleteHhResume();
  const [manualHash, setManualHash] = useState('');
  const [ok, setOk] = useState(false);

  function handlePick(hash: string) {
    if (!hash) return;
    setOk(false);
    selectResume.mutate(hash, { onSuccess: () => setOk(true) });
  }

  function handleDelete(hash: string) {
    if (!hash) return;
    const title = resumes.find((r) => r.hash === hash)?.title ?? hash;
    if (!window.confirm(`Удалить резюме «${title}» на hh.ru? Это необратимо.`)) return;
    deleteResume.mutate(hash);
  }

  const currentTitle = resumes.find((r) => r.hash === storedResumeId)?.title;

  return (
    <div style={{ marginTop: 14, paddingTop: 14, borderTop: '1px solid var(--border)' }}>
      <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 6 }}>Резюме для авто-откликов</div>
      {storedResumeId && (
        <div style={{ fontSize: 12, color: 'var(--muted)', marginBottom: 8 }}>
          Сейчас выбрано: <strong style={{ color: 'var(--text)' }}>{currentTitle ?? storedResumeId}</strong>
        </div>
      )}
      {isLoading ? (
        <Skeleton height={34} style={{ borderRadius: 8, maxWidth: 320 }} />
      ) : isError || resumes.length === 0 ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxWidth: 400 }}>
          <p style={{ fontSize: 11.5, color: 'var(--muted)', margin: 0 }}>
            {isError
              ? 'Не удалось получить список резюме с hh.ru (антибот/сессия истекла) — введите ID вручную (последняя часть URL hh.ru/resume/{ID}) или обновите список.'
              : 'Резюме не найдены. Введите ID вручную (последняя часть URL hh.ru/resume/{ID}) или обновите список.'}
          </p>
          <div style={{ display: 'flex', gap: 8, alignItems: 'flex-start' }}>
            <div style={{ flex: 1 }}>
              <Input
                placeholder="hash резюме"
                value={manualHash}
                onChange={(e) => setManualHash(e.target.value)}
              />
            </div>
            <Button size="sm" variant="secondary" onClick={() => handlePick(manualHash.trim())} disabled={!manualHash.trim() || selectResume.isPending}>
              Сохранить
            </Button>
            <Button size="sm" variant="ghost" onClick={() => refetch()} disabled={isFetching} aria-label="Обновить список">
              <ArrowClockwise size={14} className={isFetching ? 'ch-spin-ico' : undefined} />
            </Button>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => handleDelete(manualHash.trim())}
              disabled={!manualHash.trim() || deleteResume.isPending}
              aria-label="Удалить резюме"
            >
              <Trash size={14} style={{ color: 'var(--danger)' }} />
            </Button>
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', gap: 8, alignItems: 'center', maxWidth: 400 }}>
          <select
            className="input"
            value={storedResumeId}
            onChange={(e) => handlePick(e.target.value)}
            style={{ flex: 1 }}
          >
            <option value="">Выберите резюме...</option>
            {resumes.map((r) => (
              <option key={r.hash} value={r.hash}>{r.title}</option>
            ))}
          </select>
          <Button size="sm" variant="ghost" onClick={() => refetch()} disabled={isFetching} aria-label="Обновить список">
            <ArrowClockwise size={14} className={isFetching ? 'ch-spin-ico' : undefined} />
          </Button>
          <Button
            size="sm"
            variant="ghost"
            onClick={() => handleDelete(storedResumeId)}
            disabled={!storedResumeId || deleteResume.isPending}
            aria-label="Удалить резюме"
          >
            <Trash size={14} style={{ color: 'var(--danger)' }} />
          </Button>
        </div>
      )}
      {ok && (
        <div style={{ marginTop: 6, fontSize: 11.5, color: 'var(--ok)' }}>
          <CheckCircle size={12} weight="fill" style={{ marginRight: 4 }} />
          Резюме сохранено
        </div>
      )}
      {deleteResume.isError && (
        <div style={{ marginTop: 6, fontSize: 11.5, color: 'var(--danger)' }}>
          {apiErrorMessage(deleteResume.error, 'Не удалось удалить резюме')}
        </div>
      )}
    </div>
  );
}

// ─── Session connect card + modal ─────────────────────────────────────────────

// The curl-paste form is only needed to connect or re-connect - once a session
// exists it is dead weight, so it lives in a modal and the card stays compact
// (status + resume picker), matching how other sources connect (SourcesPage).
function SessionModal({
  connected,
  storedResumeId,
  onClose,
}: {
  connected: boolean;
  storedResumeId: string;
  onClose: () => void;
}) {
  const [raw, setRaw] = useState('');
  const [resumeId, setResumeId] = useState('');
  const [err, setErr] = useState('');
  const importSession = useImportHhSession();

  async function handleSubmit() {
    setErr('');
    if (!raw.trim()) { setErr('Вставьте curl-команду с cookie авторизованной сессии hh.ru'); return; }
    try {
      await importSession.mutateAsync({
        raw: raw.trim(),
        hh_resume_id: resumeId.trim() || storedResumeId || undefined,
      });
      onClose();
    } catch (e) {
      setErr(apiErrorMessage(e, 'Не удалось разобрать curl. Проверьте, что в cookie есть hhtoken/hhrole/hhuid.'));
    }
  }

  return (
    <Modal
      open
      title={connected ? 'Обновить сессию hh.ru' : 'Подключить сессию hh.ru'}
      onClose={onClose}
      footer={
        <>
          <Button variant="ghost" onClick={onClose}>Отмена</Button>
          <Button onClick={handleSubmit} disabled={importSession.isPending}>
            {importSession.isPending ? <Spinner size={13} /> : null}
            {connected ? 'Обновить сессию' : 'Подключить'}
          </Button>
        </>
      }
    >
      <p style={{ margin: '0 0 14px', fontSize: 12.5, color: 'var(--muted)', lineHeight: 1.5 }}>
        Откройте hh.ru в браузере под своим аккаунтом, скопируйте любой запрос к hh.ru
        из вкладки Network (правой кнопкой → Copy as cURL) и вставьте его сюда. Нужны
        cookie-значения hhtoken/hhrole/hhuid.
      </p>
      <Textarea
        placeholder="curl 'https://hh.ru/' -H 'cookie: hhtoken=...; hhrole=...; hhuid=...' -H 'user-agent: ...'"
        value={raw}
        onChange={(e) => setRaw(e.target.value)}
        rows={4}
        style={{ fontFamily: 'monospace', fontSize: 12 }}
      />
      {!connected && (
        <div style={{ marginTop: 10 }}>
          <Input
            label="ID резюме на hh.ru (необязательно, можно выбрать из списка после подключения)"
            placeholder="последняя часть URL hh.ru/resume/{ID}"
            value={resumeId}
            onChange={(e) => setResumeId(e.target.value)}
          />
        </div>
      )}
      <p style={{ margin: '10px 0 0', fontSize: 11.5, color: 'var(--muted)' }}>
        Источник «hh_web» появится в «Поиске» и «Авто-откликах». Вакансии, где hh.ru
        требует пройти тест/доп. анкету, пока пропускаются автоматически.
      </p>
      {err && (
        <div style={{ marginTop: 10, padding: '8px 12px', borderRadius: 8, fontSize: 12.5, color: 'var(--danger)', background: 'rgba(220,50,50,.08)', border: '1px solid rgba(220,50,50,.2)' }}>
          {err}
        </div>
      )}
    </Modal>
  );
}

function SessionCard() {
  const { data: credsResp, isLoading } = useCredentials();
  const cred = (credsResp?.data ?? []).find((c) => c.provider === 'hh_web') ?? null;
  const storedResumeId = typeof cred?.meta?.hh_resume_id === 'string' ? cred.meta.hh_resume_id : '';
  const [modalOpen, setModalOpen] = useState(false);

  return (
    <Card style={{ padding: 20, marginBottom: 20 }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        <span style={{ fontWeight: 700, fontSize: 15 }}>Сессия hh.ru</span>
        {isLoading ? null : cred ? (
          <Badge tone="green" dot>подключена</Badge>
        ) : (
          <Badge tone="faint">не подключена</Badge>
        )}
        <Button
          size="sm"
          variant={cred ? 'ghost' : 'primary'}
          onClick={() => setModalOpen(true)}
          style={{ marginLeft: 'auto' }}
        >
          {cred ? 'Обновить сессию' : 'Подключить'}
        </Button>
      </div>

      {cred ? (
        <>
          <p style={{ margin: '10px 0 0', fontSize: 11.5, color: 'var(--muted)', lineHeight: 1.5 }}>
            Приватный веб-API hh.ru без официальной проверки токена — статус означает
            «cookie распознаны», а не «сессия ещё активна». Если чаты/отклики перестанут
            работать, нажмите «Обновить сессию».
          </p>
          <ResumePicker storedResumeId={storedResumeId} />
        </>
      ) : (
        <p style={{ margin: '10px 0 0', fontSize: 12.5, color: 'var(--muted)', lineHeight: 1.5 }}>
          Подключите сессию, чтобы источник «hh_web» появился в «Поиске» и «Авто-откликах»
          и открылись чаты hh.ru.
        </p>
      )}

      {modalOpen && (
        <SessionModal
          connected={!!cred}
          storedResumeId={storedResumeId}
          onClose={() => setModalOpen(false)}
        />
      )}
    </Card>
  );
}

// ─── Chat list + thread ───────────────────────────────────────────────────────

function ChatList({ activeId, onSelect }: { activeId: string | null; onSelect: (id: string) => void }) {
  const { data: resp, isLoading } = useHhChats(true);
  const chats = (resp?.data?.items ?? []) as HhChatSummary[];

  if (isLoading) {
    return (
      <div className="ch-sidebar">
        <div className="ch-sidebar-head"><span className="ch-sidebar-title mono">Чаты hh.ru</span></div>
        <div className="ch-conv-list">
          <Skeleton height={40} style={{ margin: '4px 0', borderRadius: 10 }} />
          <Skeleton height={40} style={{ margin: '4px 0', borderRadius: 10 }} />
        </div>
      </div>
    );
  }

  return (
    <div className="ch-sidebar">
      <div className="ch-sidebar-head"><span className="ch-sidebar-title mono">Чаты hh.ru</span></div>
      <div className="ch-conv-list">
        {chats.length === 0 ? (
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

function ChatThread({ chatId }: { chatId: string | null }) {
  const { data: resp, isLoading } = useHhChat(chatId);
  const detail = resp?.data ?? null;
  const [text, setText] = useState('');
  const sendMsg = useSendHhMessage(chatId);

  function submit() {
    const trimmed = text.trim();
    if (!trimmed || !chatId) return;
    sendMsg.mutate(trimmed, { onSuccess: () => setText('') });
  }

  if (!chatId) {
    return (
      <div className="ch-main">
        <div className="ch-feed ch-feed-empty">
          <Empty title="Выберите чат" description="Слева — список чатов, полученных из сессии hh.ru." />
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
            onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit(); } }}
            disabled={!canWrite || sendMsg.isPending}
          />
          <button
            className="ch-send"
            onClick={submit}
            disabled={!canWrite || !text.trim() || sendMsg.isPending}
            aria-label="Отправить"
          >
            <PaperPlaneTilt size={17} weight="bold" />
          </button>
        </div>
      </div>
    </div>
  );
}

// ─── Root page ────────────────────────────────────────────────────────────────

// The hh.ru session body (connect + chats), without a page header - so it can be
// rendered both as its own page and inside the WebSessionsPage source tabs.
export function HhWebPanel() {
  const { data: credsResp } = useCredentials();
  const hasSession = (credsResp?.data ?? []).some((c) => c.provider === 'hh_web');
  const [activeChat, setActiveChat] = useState<string | null>(null);

  return (
    <>
      <SessionCard />

      {hasSession ? (
        <Card style={{ display: 'flex', overflow: 'hidden', height: 520 }}>
          <ChatList activeId={activeChat} onSelect={setActiveChat} />
          <ChatThread chatId={activeChat} />
        </Card>
      ) : (
        <Card style={{ padding: 24 }}>
          <Empty title="Сессия не подключена" description="Подключите сессию выше, чтобы увидеть чаты и отправлять отклики." />
        </Card>
      )}
    </>
  );
}

export function HhWebPage() {
  return (
    <>
      <PageHeader
        crumb="Профиль"
        title="hh.ru (веб-сессия)"
        sub="чаты и источник для авто-откликов через приватный веб-API hh.ru"
      />
      <HhWebPanel />
    </>
  );
}
