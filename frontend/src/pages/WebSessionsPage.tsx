import { useState } from 'react';
import { CheckCircle, Spinner, Warning } from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Card, Skeleton, Textarea } from '@/components/ui';
import { useCredentials } from '@/lib/hooks/useCredentials';
import {
  useConnectWebSession,
  useSelectSuperjobResume,
  useSendSuperjobMessage,
  useSuperjobChat,
  useSuperjobChats,
  useSuperjobResumes,
} from '@/lib/hooks/useWebSessions';
import { HhWebPanel } from './HhWebPage';
import { SessionMessenger } from './webSession/SessionMessenger';

// One place to connect and manage every cookie-session source (hh.ru, SuperJob,
// …) with a source switcher, mirroring the Monitoring page's sub-tabs. Each
// source is a reverse-engineered private web API driven by a pasted browser
// session (curl), not an official OAuth app.

type SourceKey = 'hh_web' | 'superjob';

const SOURCE_TABS: { key: SourceKey; label: string }[] = [
  { key: 'hh_web', label: 'hh.ru' },
  { key: 'superjob', label: 'SuperJob' },
];

function apiErrorMessage(error: unknown, fallback: string): string {
  const detail = (error as { response?: { data?: { error?: { message?: string } } } })?.response
    ?.data?.error?.message;
  return detail ?? fallback;
}

// ─── SuperJob session connect ─────────────────────────────────────────────────

// Same "Резюме для авто-откликов" dropdown hh has - the id is auto-detected on
// connect, this only lets the user switch between several resumes.
function SjResumePicker({ storedId }: { storedId: string }) {
  const { data: resp, isLoading } = useSuperjobResumes(true);
  const select = useSelectSuperjobResume();
  const resumes = resp?.data?.items ?? [];
  const currentTitle = resumes.find((r) => r.id === storedId)?.position;

  return (
    <div style={{ marginTop: 14, paddingTop: 14, borderTop: '1px solid var(--border)' }}>
      <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 6 }}>Резюме для авто-откликов</div>
      {storedId && (
        <div style={{ fontSize: 12, color: 'var(--muted)', marginBottom: 8 }}>
          Сейчас выбрано: <strong style={{ color: 'var(--text)' }}>{currentTitle ?? storedId}</strong>
        </div>
      )}
      {isLoading ? (
        <Skeleton height={34} style={{ borderRadius: 8, maxWidth: 320 }} />
      ) : resumes.length === 0 ? (
        <p style={{ fontSize: 11.5, color: 'var(--muted)', margin: 0, maxWidth: 400 }}>
          На SuperJob не найдено ни одного резюме — создайте его на superjob.ru, без резюме отклик
          невозможен.
        </p>
      ) : (
        <select
          className="input"
          value={storedId}
          onChange={(e) => e.target.value && select.mutate(e.target.value)}
          style={{ maxWidth: 400 }}
          disabled={select.isPending}
        >
          <option value="">Выберите резюме...</option>
          {resumes.map((r) => (
            <option key={r.id} value={r.id}>{r.position || `Резюме ${r.id}`}</option>
          ))}
        </select>
      )}
    </div>
  );
}

function SuperJobPanel() {
  const { data: credsResp } = useCredentials();
  const cred = (credsResp?.data ?? []).find((c) => c.provider === 'superjob') ?? null;
  const storedId = (cred?.meta?.sj_resume_id as string | undefined) ?? '';
  const connect = useConnectWebSession('superjob');
  const [raw, setRaw] = useState('');
  const [err, setErr] = useState('');
  const [ok, setOk] = useState(false);

  async function handleConnect() {
    setErr('');
    setOk(false);
    if (!raw.trim()) {
      setErr('Вставьте curl-команду с cookie авторизованной сессии superjob.ru');
      return;
    }
    try {
      await connect.mutateAsync({ raw });
      setOk(true);
      setRaw('');
    } catch (e) {
      setErr(apiErrorMessage(e, 'Не удалось разобрать curl. Проверьте, что в cookie есть sat/sask.'));
    }
  }

  return (
    <>
      <Card style={{ padding: 20, display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <strong>Сессия SuperJob</strong>
          {cred ? <Badge tone="green" dot>подключена</Badge> : <Badge tone="faint">не подключена</Badge>}
        </div>
        <p style={{ color: 'var(--muted)', fontSize: 13, margin: 0 }}>
          DevTools → Network → любой запрос к superjob.ru → «Copy as cURL». Резюме для откликов
          подтягивается автоматически. Отклики и сообщения работодателю идут через приватный веб-API
          от лица соискателя.
        </p>
        <Textarea
          rows={4}
          value={raw}
          onChange={(e) => setRaw(e.target.value)}
          placeholder="curl 'https://www.superjob.ru/' -H 'cookie: sat=...; sask=...' -H 'user-agent: ...'"
        />
        {err && (
          <span style={{ color: 'var(--danger)', fontSize: 13, display: 'flex', gap: 6 }}>
            <Warning size={14} /> {err}
          </span>
        )}
        {ok && (
          <span style={{ color: 'var(--ok)', fontSize: 13, display: 'flex', gap: 6 }}>
            <CheckCircle size={14} /> Сессия сохранена
          </span>
        )}
        <div>
          <Button onClick={handleConnect} disabled={connect.isPending}>
            {connect.isPending ? <Spinner size={13} /> : null} {cred ? 'Переподключить' : 'Подключить'}
          </Button>
        </div>
        {cred && <SjResumePicker storedId={storedId} />}
      </Card>

      {cred && (
        <SessionMessenger
          sourceLabel="SuperJob"
          useChats={useSuperjobChats}
          useChat={useSuperjobChat}
          useSend={useSendSuperjobMessage}
        />
      )}
    </>
  );
}

export function WebSessionsPage() {
  const [tab, setTab] = useState<SourceKey>('hh_web');

  return (
    <>
      <PageHeader
        crumb="Профиль"
        title="Веб-сессии источников"
        sub="подключение и чаты источников с авто-откликами через приватный веб-API"
      />

      <div className="mon-tabs">
        {SOURCE_TABS.map((t) => (
          <button
            key={t.key}
            className={`mon-tab${tab === t.key ? ' act' : ''}`}
            onClick={() => setTab(t.key)}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'hh_web' && <HhWebPanel />}
      {tab === 'superjob' && <SuperJobPanel />}
    </>
  );
}
