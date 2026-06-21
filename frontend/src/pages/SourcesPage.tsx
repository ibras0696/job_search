import { useState } from 'react';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Button, Chip, Modal, Toggle } from '@/components/ui';
import { Input } from '@/components/ui';
import { cn } from '@/components/ui/cn';
import { useSources } from '@/lib/hooks/useSources';
import { useCredentials, useCreateCredential, useDeleteCredential, useTestCredential } from '@/lib/hooks/useCredentials';
import type { Source } from '@/lib/api/sources';
import type { Credential } from '@/lib/api/credentials';

// SourcesPage -- wired to real endpoints per API_CONTRACT.md.
// Catalog: GET /api/v1/sources (static, no auth needed).
// Connected keys: GET /api/v1/credentials filtered kind=='source'.
// Connect: POST /api/v1/credentials { kind:'source', provider, payload, meta }.
// Test: POST /api/v1/credentials/{id}/test.
// Disconnect: DELETE /api/v1/credentials/{id}.
//
// Tier-3 parsing block: MOCK-MOCK - no /autopilot or /settings/parsing-tier3 endpoint exists.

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

// ─── Status badge helper ──────────────────────────────────────────────────────

function StatusBadge({ cred }: { cred: Credential | null }) {
  if (!cred) return <Badge tone="faint">не подключён</Badge>;
  if (cred.is_valid) return <Badge tone="green" dot>валиден</Badge>;
  return <Badge tone="red" dot>ошибка</Badge>;
}

// ─── Onboarding modal ─────────────────────────────────────────────────────────

interface ConnectModalProps {
  source: Source;
  onClose: () => void;
}

function ConnectModal({ source, onClose }: ConnectModalProps) {
  const createCred = useCreateCredential();
  const [fieldValues, setFieldValues] = useState<Record<string, string>>({});
  const [error, setError] = useState('');

  const requiredFields = source.onboarding.required_fields;

  function handleFieldChange(field: string, value: string) {
    setFieldValues((prev) => ({ ...prev, [field]: value }));
  }

  async function handleConnect(e: React.FormEvent) {
    e.preventDefault();
    setError('');
    try {
      await createCred.mutateAsync({
        kind: 'source',
        provider: source.name,
        payload: fieldValues,
      });
      onClose();
    } catch {
      setError('Не удалось подключить. Проверьте введённые данные.');
    }
  }

  const isOAuth = source.onboarding.auth_type === 'oauth2';

  return (
    <Modal
      open
      title={`Подключить ${source.name}`}
      onClose={onClose}
      footer={
        <>
          <Button variant="ghost" onClick={onClose}>Отмена</Button>
          {isOAuth ? (
            <Button
              onClick={() => {
                if (source.onboarding.setup_url) {
                  window.open(source.onboarding.setup_url, '_blank');
                }
                onClose();
              }}
            >
              <IconCheck />
              Перейти к OAuth
            </Button>
          ) : (
            <Button onClick={(e: React.MouseEvent) => { void handleConnect(e as unknown as React.FormEvent); }} disabled={createCred.isPending}>
              <IconCheck />
              {createCred.isPending ? 'Подключаем...' : 'Подключить и проверить'}
            </Button>
          )}
        </>
      }
    >
      {source.onboarding.instructions && (
        <div className="alert alert-warn" style={{ marginBottom: 14 }}>
          <IconInfo />
          {source.onboarding.instructions}
        </div>
      )}

      {isOAuth ? (
        <p style={{ fontSize: 13.5, color: 'var(--muted)', lineHeight: 1.6 }}>
          {source.name} использует OAuth2. Нажмите кнопку ниже, чтобы перейти на страницу авторизации.
          {source.onboarding.setup_url && (
            <> Или откройте вручную: <a className="link" href={source.onboarding.setup_url} target="_blank" rel="noopener">{source.onboarding.setup_url}</a></>
          )}
        </p>
      ) : (
        <>
          {requiredFields.map((field) => (
            <Input
              key={field}
              label={field}
              type={field.toLowerCase().includes('key') || field.toLowerCase().includes('secret') || field.toLowerCase().includes('token') ? 'password' : 'text'}
              placeholder={field}
              value={fieldValues[field] ?? ''}
              onChange={(e) => handleFieldChange(field, e.target.value)}
            />
          ))}
          {requiredFields.length === 0 && (
            <p style={{ fontSize: 13.5, color: 'var(--muted)' }}>Для подключения не требуются дополнительные поля.</p>
          )}
        </>
      )}

      {error && (
        <div style={{ color: 'var(--danger)', fontSize: 13, marginTop: 10, padding: '8px 12px', background: 'rgba(220,50,50,0.08)', borderRadius: 7 }}>
          {error}
        </div>
      )}

      {source.onboarding.docs_url && (
        <p className="field-help" style={{ marginTop: 12 }}>
          Документация:{' '}
          <a className="link" href={source.onboarding.docs_url} target="_blank" rel="noopener">
            {source.onboarding.docs_url}
          </a>
        </p>
      )}
    </Modal>
  );
}

// ─── Source catalog card ──────────────────────────────────────────────────────

interface SourceCardProps {
  source: Source;
  cred: Credential | null;
}

function SourceCard({ source, cred }: SourceCardProps) {
  const deleteCred = useDeleteCredential();
  const testCred = useTestCredential();
  const [showConnect, setShowConnect] = useState(false);
  const [testResult, setTestResult] = useState<{ is_valid: boolean; detail: string | null } | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const caps = source.capabilities;
  const capLabel = [
    source.onboarding.auth_type === 'oauth2' ? 'OAuth2' : 'API-key',
    caps.can_read ? 'читать' : null,
    caps.can_apply ? 'откликаться' : null,
  ].filter(Boolean).join(' - ');

  // derive initials from source name for logo placeholder
  const logoText = source.name.slice(0, 2).toUpperCase();
  // simple deterministic color from name
  const colors = ['#d6001c', '#0a7c3f', '#5b3df5', '#111418', '#0e7bbd', '#f57c00', '#7c3aed'];
  const colorIdx = source.name.split('').reduce((a, c) => a + c.charCodeAt(0), 0) % colors.length;
  const logoBg = colors[colorIdx];

  async function handleTest() {
    if (!cred) return;
    setTestResult(null);
    const result = await testCred.mutateAsync(cred.id);
    if (result) setTestResult({ is_valid: result.is_valid, detail: result.detail });
  }

  async function handleDelete() {
    if (!cred) return;
    await deleteCred.mutateAsync(cred.id);
    setConfirmDelete(false);
    setTestResult(null);
  }

  return (
    <div className="card conn">
      <div className="conn-top">
        <span className="conn-logo" style={{ background: logoBg }}>
          {logoText}
        </span>
        <div className="conn-meta">
          <h3>
            {source.name} <StatusBadge cred={cred} />
          </h3>
          <div className="cap">{capLabel}</div>
          {caps.rate_limit_per_min > 0 && (
            <div className="cap" style={{ fontSize: 11, color: 'var(--muted)' }}>
              {caps.rate_limit_per_min} req/min
            </div>
          )}
        </div>
      </div>

      <div className="conn-key" style={{ color: cred ? (cred.is_valid ? undefined : 'var(--danger)') : 'var(--muted)' }}>
        {cred && !cred.is_valid ? <IconInfo /> : <IconLock />}
        {cred
          ? (cred.masked ?? 'ключ добавлен')
          : caps.requires_oauth ? 'требуется OAuth2' : 'не подключён'
        }
      </div>

      <div className="conn-actions">
        {!cred ? (
          <Button size="sm" className={cn('btn', 'btn-primary', 'btn-sm')} onClick={() => setShowConnect(true)}>
            Подключить
          </Button>
        ) : (
          <>
            <Button size="sm" variant="secondary" onClick={handleTest} disabled={testCred.isPending}>
              {testCred.isPending ? 'Проверка...' : <><IconCheck />Тест</>}
            </Button>
            {!cred.is_valid ? (
              <Button size="sm" variant="danger" onClick={() => setShowConnect(true)}>Исправить ключ</Button>
            ) : (
              <Button size="sm" variant="ghost" onClick={() => setShowConnect(true)}>
                {caps.requires_oauth ? 'Переподключить' : 'Изменить'}
              </Button>
            )}
            {confirmDelete ? (
              <>
                <Button size="sm" variant="danger" onClick={handleDelete} disabled={deleteCred.isPending}>
                  {deleteCred.isPending ? '...' : 'Удалить'}
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setConfirmDelete(false)}>Нет</Button>
              </>
            ) : (
              <Button size="sm" variant="ghost" onClick={() => setConfirmDelete(true)} style={{ color: 'var(--danger)' }}>
                Отключить
              </Button>
            )}
          </>
        )}
      </div>

      {testResult !== null && (
        <div style={{ marginTop: 10, fontSize: 12.5, padding: '6px 10px', borderRadius: 7, color: testResult.is_valid ? 'var(--ok)' : 'var(--danger)', background: testResult.is_valid ? 'rgba(22,179,100,0.08)' : 'rgba(220,50,50,0.08)' }}>
          {testResult.is_valid ? 'Ключ работает' : `Ошибка: ${testResult.detail ?? 'недействителен'}`}
        </div>
      )}

      {showConnect && <ConnectModal source={source} onClose={() => setShowConnect(false)} />}
    </div>
  );
}

// ─── Tier-3 parsing block ─────────────────────────────────────────────────────

function Tier3Block() {
  // MOCK-MOCK: tier3 enabled state - no /autopilot or /settings/parsing-tier3 endpoint exists
  const [enabled, setEnabled] = useState(false);

  return (
    <div className="tier3">
      <div className="tier3-head">
        <span className="ic"><IconWarn /></span>
        <div style={{ flex: 1 }}>
          <h3>LinkedIn - Хабр - Avito - Djinni</h3>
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

// ─── Loading skeleton ─────────────────────────────────────────────────────────

function SkeletonCard() {
  return (
    <div className="card conn" style={{ opacity: 0.5 }}>
      <div style={{ height: 56, background: 'var(--surface2)', borderRadius: 8, marginBottom: 12 }} />
      <div style={{ height: 20, background: 'var(--surface2)', borderRadius: 6, marginBottom: 10, width: '60%' }} />
      <div style={{ height: 32, background: 'var(--surface2)', borderRadius: 8, width: '40%' }} />
    </div>
  );
}

// ─── Empty catalog state ──────────────────────────────────────────────────────

function EmptyCatalog() {
  return (
    <div style={{ color: 'var(--muted)', fontSize: 14, padding: '24px 0' }}>
      Нет доступных источников. Проверьте соединение.
    </div>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function SourcesPage() {
  const { data: sources, isLoading: sourcesLoading } = useSources();
  const { data: credsEnvelope, isLoading: credsLoading } = useCredentials();

  const isLoading = sourcesLoading || credsLoading;

  const allSources = sources ?? [];
  const allCreds = credsEnvelope?.data ?? [];

  // Separate catalog into source platforms vs LLM (sources endpoint only has platforms;
  // LLM providers come from /credentials kind='llm' but have NO catalog entry in /sources)
  const sourceCreds = allCreds.filter((c) => c.kind === 'source');
  const llmCreds = allCreds.filter((c) => c.kind === 'llm');

  // Find credential for a source by matching provider name (case-insensitive)
  function credForSource(source: Source): Credential | null {
    return sourceCreds.find(
      (c) => c.provider.toLowerCase() === source.name.toLowerCase()
    ) ?? null;
  }

  const totalConnected = allCreds.filter((c) => c.is_valid).length;
  const total = allCreds.length;
  const subTitle = total > 0
    ? `${total} ключей - ${totalConnected} валидны`
    : isLoading ? undefined : 'Нет подключённых источников';

  return (
    <>
      <PageHeader
        crumb="Настройка"
        title="Источники и ключи"
        sub={subTitle}
        actions={
          <Button onClick={() => {/* open first unconnected - handled per card */}}>
            <IconPlus />
            Добавить
          </Button>
        }
      />

      {/* Площадки вакансий */}
      <div className="sg-h">
        <h2>Площадки вакансий</h2>
        <span className="hint">Авто-отклик легален только через официальный API</span>
      </div>
      {isLoading ? (
        <div className="conn-grid">
          <SkeletonCard />
          <SkeletonCard />
          <SkeletonCard />
        </div>
      ) : allSources.length === 0 ? (
        <EmptyCatalog />
      ) : (
        <div className="conn-grid">
          {allSources.map((source) => (
            <SourceCard key={source.name} source={source} cred={credForSource(source)} />
          ))}
        </div>
      )}

      {/* AI-провайдеры */}
      <div className="sg-h">
        <h2>AI-провайдеры</h2>
        <span className="hint">Bring-your-own-key - ключ хранится зашифрованным</span>
      </div>
      {isLoading ? (
        <div className="conn-grid">
          <SkeletonCard />
        </div>
      ) : llmCreds.length === 0 ? (
        <div style={{ color: 'var(--muted)', fontSize: 14, padding: '24px 0' }}>
          AI-ключи не добавлены. Добавьте их в разделе "Настройки".
        </div>
      ) : (
        <div className="conn-grid">
          {llmCreds.map((cred) => (
            <LlmCredCard key={cred.id} cred={cred} />
          ))}
        </div>
      )}

      {/* Tier-3 парсинг */}
      <div className="sg-h">
        <h2>Контур парсинга</h2>
        <span className="hint">Tier 3 - по умолчанию выключен</span>
      </div>
      <Tier3Block />
    </>
  );
}

// ─── LLM credential card (display-only; management in Settings) ───────────────

function LlmCredCard({ cred }: { cred: Credential }) {
  const testCred = useTestCredential();
  const deleteCred = useDeleteCredential();
  const [testResult, setTestResult] = useState<{ is_valid: boolean; detail: string | null } | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const metaModel = typeof cred.meta?.['model'] === 'string' ? cred.meta['model'] : null;

  async function handleTest() {
    setTestResult(null);
    const result = await testCred.mutateAsync(cred.id);
    if (result) setTestResult({ is_valid: result.is_valid, detail: result.detail });
  }

  async function handleDelete() {
    await deleteCred.mutateAsync(cred.id);
  }

  return (
    <div className="card conn">
      <div className="conn-top">
        <span className="conn-logo" style={{ background: '#10a37f' }}>
          {cred.provider.slice(0, 2).toUpperCase()}
        </span>
        <div className="conn-meta">
          <h3>
            {cred.provider} <StatusBadge cred={cred} />
          </h3>
          <div className="cap">{metaModel ?? 'llm'}</div>
        </div>
      </div>

      <div className="conn-key" style={{ color: cred.is_valid ? undefined : 'var(--danger)' }}>
        <IconLock />
        {cred.masked ?? 'ключ скрыт'}
      </div>

      <div className="conn-actions">
        <Button size="sm" variant="secondary" onClick={handleTest} disabled={testCred.isPending}>
          {testCred.isPending ? 'Проверка...' : <><IconCheck />Тест</>}
        </Button>
        {confirmDelete ? (
          <>
            <Button size="sm" variant="danger" onClick={handleDelete} disabled={deleteCred.isPending}>
              {deleteCred.isPending ? '...' : 'Удалить'}
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setConfirmDelete(false)}>Нет</Button>
          </>
        ) : (
          <Button size="sm" variant="ghost" onClick={() => setConfirmDelete(true)} style={{ color: 'var(--danger)' }}>
            Удалить
          </Button>
        )}
      </div>

      {testResult !== null && (
        <div style={{ marginTop: 10, fontSize: 12.5, padding: '6px 10px', borderRadius: 7, color: testResult.is_valid ? 'var(--ok)' : 'var(--danger)', background: testResult.is_valid ? 'rgba(22,179,100,0.08)' : 'rgba(220,50,50,0.08)' }}>
          {testResult.is_valid ? 'Ключ работает' : `Ошибка: ${testResult.detail ?? 'недействителен'}`}
        </div>
      )}
    </div>
  );
}
