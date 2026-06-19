import { useState } from 'react';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Chip, Modal, Toggle } from '@/components/ui';
import { Input } from '@/components/ui';
import { cn } from '@/components/ui/cn';
// Credential type is defined locally as UiCred for the mock data layer.
// Once the backend is ready, it will be replaced with the Credential type
// from @/lib/api/credentials and mapped to UiCred for display.

// ─── SourcesPage — 1:1 with design/app/sources.html ─────────────────────────
// All credential data is MOCK-MOCK (TZ §23) until GET /api/v1/credentials
// is wired. Test button wires to POST /api/v1/credentials/{id}/test.

// ─── SVG icon helpers ─────────────────────────────────────────────────────────

function IconLock() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="11" width="18" height="10" rx="2" /><path d="M7 11V8a5 5 0 0 1 10 0v3" />
    </svg>
  );
}

function IconInfo() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="9" /><path d="M12 8v4M12 16h.01" />
    </svg>
  );
}

function IconCheck() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M20 6L9 17l-5-5" />
    </svg>
  );
}

function IconWarn() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 9v4M12 17h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" />
    </svg>
  );
}

function IconPlus() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <path d="M12 5v14M5 12h14" />
    </svg>
  );
}

// ─── MOCK-MOCK credential list — replace with GET /api/v1/credentials ─────────
//
// Shape mirrors backend Credential model (TZ §6, §5.3).
// Statuses:  valid | invalid | not_connected
// kind:      source | llm

type CredStatus = 'valid' | 'invalid' | 'not_connected';

interface UiCred {
  id: string;
  kind: 'source' | 'llm';
  provider: string;
  label: string;
  cap: string;
  logoText?: string;
  logoBg: string;
  logoSvg?: React.ReactNode;
  status: CredStatus;
  maskedKey?: string;       // e.g. "token ••••a4f9 · обновится 28.06"
  keyNote?: string;         // info note when not connected or error
  errorMsg?: string;        // when status === 'invalid'
  isDefault?: boolean;
  authType: 'oauth2' | 'api_key';
  onboardingTitle?: string;
  onboardingAlert?: string;
  onboardingSteps?: { text: React.ReactNode }[];
  onboardingFields?: { label: string; placeholder: string; type?: string }[];
  docsUrl?: string;
  docsLabel?: string;
}

// MOCK-MOCK: replace with GET /api/v1/credentials (parsed from Credential[])
const MOCK_MOCK_sources: UiCred[] = [
  {
    id: 'hh',
    kind: 'source',
    provider: 'hh',
    label: 'hh.ru',
    cap: 'OAuth2 · читать + откликаться',
    logoText: 'hh',
    logoBg: '#d6001c',
    status: 'valid',
    maskedKey: 'token ••••a4f9 · обновится 28.06',
    authType: 'oauth2',
  },
  {
    id: 'superjob',
    kind: 'source',
    provider: 'superjob',
    label: 'SuperJob',
    cap: 'API-key · читать + откликаться',
    logoText: 'SJ',
    logoBg: '#0a7c3f',
    status: 'valid',
    maskedKey: 'key ••••7b2c',
    authType: 'api_key',
  },
  {
    id: 'adzuna',
    kind: 'source',
    provider: 'adzuna',
    label: 'Adzuna',
    cap: 'API-key · только чтение',
    logoText: 'Az',
    logoBg: '#5b3df5',
    status: 'not_connected',
    keyNote: 'агрегатор - отклик идёт на исходную площадку',
    authType: 'api_key',
    onboardingTitle: 'Подключить Adzuna',
    onboardingAlert: 'Adzuna - агрегатор. Доступно только чтение вакансий; отклик отправляется на исходную площадку.',
    onboardingSteps: [
      { text: <>Зарегистрируйтесь как разработчик на <a href="https://developer.adzuna.com" target="_blank" rel="noopener" className="link">developer.adzuna.com</a> и создайте приложение.</> },
      { text: <>Скопируйте <b>App ID</b> и <b>App Key</b> из раздела «Your apps».</> },
      { text: <>Вставьте их ниже и нажмите «Подключить и проверить».</> },
    ],
    onboardingFields: [
      { label: 'App ID', placeholder: 'напр. 1a2b3c4d' },
      { label: 'App Key', placeholder: '••••••••••••••••', type: 'password' },
    ],
    docsUrl: 'https://developer.adzuna.com/docs',
    docsLabel: 'developer.adzuna.com/docs',
  },
  {
    id: 'theirstack',
    kind: 'source',
    provider: 'theirstack',
    label: 'TheirStack',
    cap: 'API-key · только чтение',
    logoText: 'TS',
    logoBg: '#111418',
    status: 'invalid',
    errorMsg: '401 - ключ недействителен',
    authType: 'api_key',
  },
];

// MOCK-MOCK: replace with GET /api/v1/credentials (kind=llm filtered)
const MOCK_MOCK_llms: UiCred[] = [
  {
    id: 'openai',
    kind: 'llm',
    provider: 'openai',
    label: 'OpenAI',
    cap: 'gpt-4o · api.openai.com',
    logoBg: '#10a37f',
    logoSvg: (
      <svg viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2" strokeLinejoin="round">
        <path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3Z" />
      </svg>
    ),
    status: 'valid',
    maskedKey: 'sk-••••f3a1',
    isDefault: true,
    authType: 'api_key',
  },
  {
    id: 'anthropic',
    kind: 'llm',
    provider: 'anthropic',
    label: 'Anthropic',
    cap: 'Claude Opus / Haiku',
    logoText: 'An',
    logoBg: '#d97757',
    status: 'not_connected',
    keyNote: 'Opus - глубокий анализ, Haiku - массовый скоринг',
    authType: 'api_key',
    onboardingTitle: 'Подключить Anthropic',
    onboardingSteps: [
      { text: <>Перейдите на <a href="https://console.anthropic.com/api-keys" target="_blank" rel="noopener" className="link">console.anthropic.com/api-keys</a> и создайте ключ.</> },
      { text: <>Вставьте ключ ниже.</> },
    ],
    onboardingFields: [
      { label: 'API Key', placeholder: 'sk-ant-••••••••••••', type: 'password' },
    ],
    docsUrl: 'https://docs.anthropic.com',
    docsLabel: 'docs.anthropic.com',
  },
];

// ─── Status badge helper ──────────────────────────────────────────────────────

function StatusBadge({ status }: { status: CredStatus }) {
  if (status === 'valid') return <Badge tone="green" dot>валиден</Badge>;
  if (status === 'invalid') return <Badge tone="red" dot>ошибка</Badge>;
  return <Badge tone="faint">не подключён</Badge>;
}

// ─── Credential card ──────────────────────────────────────────────────────────

function ConnCard({
  cred,
  onConnect,
}: {
  cred: UiCred;
  onConnect: (cred: UiCred) => void;
}) {
  const [testing, setTesting] = useState(false);

  // MOCK-MOCK: test button wires to POST /api/v1/credentials/{id}/test
  async function handleTest() {
    setTesting(true);
    await new Promise((r) => setTimeout(r, 1100)); // simulated call
    setTesting(false);
  }

  const keyLineStyle: React.CSSProperties =
    cred.status === 'invalid'
      ? { color: 'var(--danger)' }
      : cred.status === 'not_connected'
      ? { color: 'var(--faint)' }
      : {};

  return (
    <div className="card conn">
      <div className="conn-top">
        <span className="conn-logo" style={{ background: cred.logoBg }}>
          {cred.logoSvg ?? cred.logoText}
        </span>
        <div className="conn-meta">
          <h3>
            {cred.label} <StatusBadge status={cred.status} />
            {cred.isDefault && <Badge tone="blue">по умолчанию</Badge>}
          </h3>
          <div className="cap">{cred.cap}</div>
        </div>
      </div>

      <div className="conn-key" style={keyLineStyle}>
        {cred.status === 'invalid' ? <IconInfo /> : <IconLock />}
        {cred.errorMsg ?? cred.maskedKey ?? cred.keyNote}
      </div>

      <div className="conn-actions">
        {cred.status === 'not_connected' ? (
          <Button size="sm" className={cn('btn', 'btn-primary', 'btn-sm')} onClick={() => onConnect(cred)}>
            Подключить
          </Button>
        ) : (
          <>
            <Button size="sm" variant="secondary" onClick={handleTest} disabled={testing}>
              {testing ? 'Проверка...' : <><IconCheck />Тест</>}
            </Button>
            {cred.status === 'invalid' ? (
              <Button size="sm" variant="danger" onClick={() => onConnect(cred)}>Исправить ключ</Button>
            ) : (
              <Button size="sm" variant="ghost">
                {cred.authType === 'oauth2' ? 'Переподключить' : 'Изменить'}
              </Button>
            )}
          </>
        )}
      </div>
    </div>
  );
}

// ─── Onboarding modal ─────────────────────────────────────────────────────────

function OnboardingModal({
  cred,
  onClose,
}: {
  cred: UiCred | null;
  onClose: () => void;
}) {
  const [fieldValues, setFieldValues] = useState<Record<string, string>>({});
  const [connecting, setConnecting] = useState(false);

  if (!cred) return null;

  function handleFieldChange(label: string, value: string) {
    setFieldValues((prev) => ({ ...prev, [label]: value }));
  }

  // MOCK-MOCK: connect wires to POST /api/v1/credentials or OAuth start
  async function handleConnect() {
    setConnecting(true);
    await new Promise((r) => setTimeout(r, 800));
    setConnecting(false);
    onClose();
  }

  return (
    <Modal
      open
      title={cred.onboardingTitle ?? `Подключить ${cred.label}`}
      onClose={onClose}
      footer={
        <>
          <Button variant="ghost" onClick={onClose}>Отмена</Button>
          <Button onClick={handleConnect} disabled={connecting}>
            <IconCheck />
            {connecting ? 'Подключаем...' : 'Подключить и проверить'}
          </Button>
        </>
      }
    >
      {cred.onboardingAlert && (
        <div className="alert alert-warn">
          <IconInfo />
          {cred.onboardingAlert}
        </div>
      )}

      {cred.onboardingSteps && (
        <div className="steps-ol">
          {cred.onboardingSteps.map((step, i) => (
            <div key={i} className="step-li">
              <span className="n" />
              <div>{step.text}</div>
            </div>
          ))}
        </div>
      )}

      {cred.onboardingFields?.map((field) => (
        <Input
          key={field.label}
          label={field.label}
          type={field.type ?? 'text'}
          placeholder={field.placeholder}
          value={fieldValues[field.label] ?? ''}
          onChange={(e) => handleFieldChange(field.label, e.target.value)}
        />
      ))}

      {cred.docsUrl && (
        <p className="field-help">
          Документация площадки:{' '}
          <a className="link" href={cred.docsUrl} target="_blank" rel="noopener">
            {cred.docsLabel ?? cred.docsUrl}
          </a>
        </p>
      )}
    </Modal>
  );
}

// ─── Tier-3 parsing block ─────────────────────────────────────────────────────

function Tier3Block() {
  // MOCK-MOCK: tier3 enabled state wires to PATCH /api/v1/settings/parsing-tier3
  const [enabled, setEnabled] = useState(false);

  return (
    <div className="tier3">
      <div className="tier3-head">
        <span className="ic"><IconWarn /></span>
        <div style={{ flex: 1 }}>
          <h3>LinkedIn · Хабр · Avito · Djinni</h3>
          <p>Без официального API. Парсинг на свой риск, отдельным плагином, со связкой вашего аккаунта площадки.</p>
        </div>
        <Toggle checked={enabled} onChange={setEnabled} ariaLabel="Включить контур парсинга" />
      </div>
      <div className="tier3-list">
        {['LinkedIn', 'Хабр Карьера', 'Avito Работа', 'Djinni'].map((name) => (
          <Chip key={name}>{name}</Chip>
        ))}
      </div>
    </div>
  );
}

// ─── Summary subtitle ─────────────────────────────────────────────────────────

function buildSubtitle(sources: UiCred[], llms: UiCred[]) {
  const all = [...sources, ...llms];
  const total = all.length;
  const valid = all.filter((c) => c.status === 'valid').length;
  // MOCK-MOCK: counts from GET /api/v1/credentials summary
  return `${total} подключений · ${valid} валидны`;
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function SourcesPage() {
  const [modalCred, setModalCred] = useState<UiCred | null>(null);

  // MOCK-MOCK: these lists come from GET /api/v1/credentials once backend is ready.
  // Until then they are static fixtures marked above.
  const sources = MOCK_MOCK_sources;
  const llms = MOCK_MOCK_llms;

  return (
    <>
      <PageHeader
        crumb="Настройка"
        title="Источники и ключи"
        sub={buildSubtitle(sources, llms)}
        actions={
          <Button onClick={() => setModalCred(sources.find((c) => c.status === 'not_connected') ?? null)}>
            <IconPlus />
            Добавить
          </Button>
        }
      />

      {/* ── Площадки вакансий ──────────────────────────────────────────── */}
      <div className="sg-h">
        <h2>Площадки вакансий</h2>
        <span className="hint">Авто-отклик легален только через официальный API</span>
      </div>
      <div className="conn-grid">
        {sources.map((c) => (
          <ConnCard key={c.id} cred={c} onConnect={setModalCred} />
        ))}
      </div>

      {/* ── AI-провайдеры ──────────────────────────────────────────────── */}
      <div className="sg-h">
        <h2>AI-провайдеры</h2>
        <span className="hint">Bring-your-own-key · ключ хранится зашифрованным</span>
      </div>
      <div className="conn-grid">
        {llms.map((c) => (
          <ConnCard key={c.id} cred={c} onConnect={setModalCred} />
        ))}
      </div>

      {/* ── Tier-3 парсинг ────────────────────────────────────────────── */}
      <div className="sg-h">
        <h2>Контур парсинга</h2>
        <span className="hint">Tier 3 · по умолчанию выключен</span>
      </div>
      <Tier3Block />

      {/* ── Onboarding modal ──────────────────────────────────────────── */}
      {modalCred && <OnboardingModal cred={modalCred} onClose={() => setModalCred(null)} />}
    </>
  );
}
