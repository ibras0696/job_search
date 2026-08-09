import { useState, useEffect } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  User,
  Lightning,
  Sun,
  Lock,
  Trash,
  Moon,
  Desktop,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Skeleton } from '@/components/ui';
import { useTheme } from '@/contexts/ThemeContext';
import { useAuth } from '@/contexts/AuthContext';
import { useMe, useUpdateMe, useChangePassword, useDeleteMe } from '@/lib/hooks/useSettings';
import { useCredentials, useCreateCredential, useDeleteCredential, useImportOpenAiAccount, useImportOpenAiCredential, usePollOpenAiAccount, useStartOpenAiAccount, useTestCredential, useUpdateCredential } from '@/lib/hooks/useCredentials';
import { aiApi } from '@/lib/api/ai';
import type { Credential } from '@/lib/api/credentials';

// SettingsPage - wired to real endpoints per API_CONTRACT.md.
// Profile: GET/PATCH /api/v1/users/me (real).
// AI keys: GET/POST/DELETE/test /api/v1/credentials filtered kind=='llm' (real).
// Theme: ThemeContext (local).
// Security: POST /auth/change-password (real). Sessions - no endpoint yet.
// Account: DELETE /users/me (real).

function apiErrorMessage(error: unknown, fallback: string): string {
  const response = (error as { response?: { data?: { error?: { message?: string } | null } } })?.response;
  return response?.data?.error?.message ?? (error instanceof Error ? error.message : fallback);
}

// ─── Profile section ──────────────────────────────────────────────────────────

function ProfileSection() {
  const { user } = useAuth();
  const { data: meEnvelope, isLoading } = useMe();
  const { mutate: updateMe, isPending: isSaving } = useUpdateMe();

  // meEnvelope is the full ApiResponse envelope; payload is at meEnvelope.data
  const meData = meEnvelope?.data ?? null;

  const [displayName, setDisplayName] = useState('');
  const [email, setEmail] = useState('');
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    // meData is RawUser (snake_case from backend); user from AuthContext uses displayName
    const name = meData?.display_name ?? user?.displayName ?? '';
    const em = meData?.email ?? user?.email ?? '';
    setDisplayName(name ?? '');
    setEmail(em);
  }, [meData, user]);

  function handleSave() {
    updateMe({ display_name: displayName }, {
      onSuccess: () => {
        setSaved(true);
        setTimeout(() => setSaved(false), 2000);
      },
    });
  }

  const initials = displayName
    ? displayName
        .split(' ')
        .map((p) => p[0])
        .join('')
        .slice(0, 2)
        .toUpperCase()
    : email.slice(0, 2).toUpperCase();

  return (
    <div className="card set-card">
      <h2>
        <User size={17} weight="duotone" />
        Профиль
      </h2>
      <div className="desc">Эти данные видит только вы и работодатели, которым отправляете отклик.</div>

      {isLoading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <Skeleton height={64} width={64} style={{ borderRadius: 18 }} />
          <Skeleton height={36} width="100%" />
          <Skeleton height={36} width="100%" />
        </div>
      ) : (
        <>
          <div className="prof-top">
            <span className="av av-lg">{initials}</span>
            <div>
              <div style={{ fontWeight: 600, fontSize: 15 }}>{displayName || 'Не задано'}</div>
              {/* MOCK-MOCK: avatar upload - no POST /api/v1/users/me/avatar endpoint exists */}
              <div className="ch" style={{ fontSize: 13, color: 'var(--muted)' }}>
                Смена фото недоступна
              </div>
            </div>
          </div>
          <div className="form-grid">
            <div className="input-wrap">
              <label className="input-label">Отображаемое имя</label>
              <input
                className="input"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
              />
            </div>
            <div className="input-wrap">
              <label className="input-label">Email</label>
              <input
                className="input"
                type="email"
                value={email}
                readOnly
                style={{ color: 'var(--muted)' }}
              />
            </div>
          </div>
          <div style={{ marginTop: 18, display: 'flex', justifyContent: 'flex-end', gap: 10, alignItems: 'center' }}>
            {saved && (
              <span style={{ fontFamily: "'Geist Mono'", fontSize: 12, color: 'var(--ok)' }}>
                Сохранено
              </span>
            )}
            <button
              className="btn btn-primary"
              onClick={handleSave}
              disabled={isSaving}
            >
              {isSaving ? 'Сохранение...' : 'Сохранить'}
            </button>
          </div>
        </>
      )}
    </div>
  );
}

// ─── AI keys section ──────────────────────────────────────────────────────────

function AiKeyRow({ cred }: { cred: Credential }) {
  const deleteCred = useDeleteCredential();
  const testCred = useTestCredential();
  const updateCred = useUpdateCredential();
  const [testResult, setTestResult] = useState<{ is_valid: boolean; detail: string | null } | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  async function handleTest() {
    setTestResult(null);
    const result = await testCred.mutateAsync(cred.id);
    if (result) setTestResult({ is_valid: result.is_valid, detail: result.detail });
  }

  async function handleDelete() {
    await deleteCred.mutateAsync(cred.id);
  }

  const metaModel = typeof cred.meta?.['model'] === 'string' ? cred.meta['model'] : null;

  return (
    <div className="set-row" style={{ flexDirection: 'column', alignItems: 'flex-start', gap: 10 }}>
      <div style={{ display: 'flex', width: '100%', alignItems: 'center', gap: 10 }}>
        <div style={{ flex: 1 }}>
          <div className="lbl" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            {cred.provider}
            {cred.auth_type === 'openai_account' && (
              <span style={{ fontSize: 11, color: 'var(--accent)', background: 'var(--accent-soft)', borderRadius: 6, padding: '1px 7px', fontWeight: 600 }}>аккаунт</span>
            )}
            {cred.is_default && (
              <span style={{ fontSize: 11, color: 'var(--ink)', background: 'var(--surface2)', borderRadius: 6, padding: '1px 7px', fontWeight: 600 }}>по умолчанию</span>
            )}
            {cred.is_valid ? (
              <span style={{ fontSize: 11, color: 'var(--ok)', background: 'rgba(22,179,100,0.12)', borderRadius: 6, padding: '1px 7px', fontWeight: 600 }}>валиден</span>
            ) : (
              <span style={{ fontSize: 11, color: 'var(--danger)', background: 'rgba(220,50,50,0.1)', borderRadius: 6, padding: '1px 7px', fontWeight: 600 }}>ошибка</span>
            )}
          </div>
          <div className="hint">
            {cred.masked ?? 'ключ скрыт'}
            {metaModel ? ` - ${metaModel}` : ''}
          </div>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          {!cred.is_default && (
            <button
              className="btn btn-ghost btn-sm"
              onClick={() => updateCred.mutate({ id: cred.id, data: { is_default: true } })}
              disabled={updateCred.isPending}
            >
              По умолчанию
            </button>
          )}
          <button
            className="btn btn-secondary btn-sm"
            onClick={handleTest}
            disabled={testCred.isPending}
          >
            {testCred.isPending ? 'Проверка...' : 'Тест'}
          </button>
          {confirmDelete ? (
            <>
              <button className="btn btn-danger btn-sm" onClick={handleDelete} disabled={deleteCred.isPending}>
                {deleteCred.isPending ? '...' : 'Удалить'}
              </button>
              <button className="btn btn-ghost btn-sm" onClick={() => setConfirmDelete(false)}>Нет</button>
            </>
          ) : (
            <button className="btn btn-ghost btn-sm" style={{ color: 'var(--danger)' }} onClick={() => setConfirmDelete(true)}>
              Удалить
            </button>
          )}
        </div>
      </div>
      {testResult !== null && (
        <div style={{ fontSize: 12.5, color: testResult.is_valid ? 'var(--ok)' : 'var(--danger)', padding: '6px 10px', background: testResult.is_valid ? 'rgba(22,179,100,0.08)' : 'rgba(220,50,50,0.08)', borderRadius: 7, width: '100%' }}>
          {testResult.is_valid ? 'Ключ работает' : `Ошибка: ${testResult.detail ?? 'недействителен'}`}
        </div>
      )}
    </div>
  );
}

function AddAiKeyForm({ onDone }: { onDone: () => void }) {
  const createCred = useCreateCredential();
  const importOpenAi = useImportOpenAiCredential();
  const importOpenAiAccount = useImportOpenAiAccount();
  const startOpenAiAccount = useStartOpenAiAccount();
  const pollOpenAiAccount = usePollOpenAiAccount();
  const testCred = useTestCredential();
  const [mode, setMode] = useState<AiKeyMode>('api_key');
  const [provider, setProvider] = useState<AiProvider>('openai');
  const [apiKey, setApiKey] = useState('');
  const [baseUrl, setBaseUrl] = useState('');
  const [model, setModel] = useState('');
  const [timewebMode, setTimewebMode] = useState<'agent' | 'gateway'>('agent');
  const [agentId, setAgentId] = useState('');
  const [rawJson, setRawJson] = useState('');
  const [accountToken, setAccountToken] = useState('');
  const [deviceCode, setDeviceCode] = useState('');
  const [deviceInfo, setDeviceInfo] = useState<{ user_code: string; verification_uri: string; verification_uri_complete: string | null } | null>(null);
  const [error, setError] = useState('');
  const keyField = AI_KEY_FIELD[provider];
  const showOpenAiModes = provider === 'openai';

  useEffect(() => {
    if (!showOpenAiModes && mode !== 'api_key') {
      setMode('api_key');
    }
  }, [mode, showOpenAiModes]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError('');
    const meta: Record<string, string> = {};
    if (mode === 'openai_account') {
      try {
        if (accountToken.trim()) {
          const created = await importOpenAiAccount.mutateAsync({ raw: accountToken.trim(), is_default: true });
          if (created?.id) await testCred.mutateAsync(created.id);
          onDone();
          return;
        }
        if (!deviceCode) {
          const started = await startOpenAiAccount.mutateAsync();
          if (!started) { setError('Не удалось начать OpenAI login.'); return; }
          setDeviceCode(started.device_code);
          setDeviceInfo({
            user_code: started.user_code,
            verification_uri: started.verification_uri,
            verification_uri_complete: started.verification_uri_complete,
          });
          return;
        }
        const created = await pollOpenAiAccount.mutateAsync({
          device_code: deviceCode,
          user_code: deviceInfo?.user_code,
          is_default: true,
        });
        if (!created) { setError('Вход ещё не завершён. Откройте ссылку, введите код и повторите проверку.'); return; }
        onDone();
      } catch (err) {
        setError(apiErrorMessage(err, 'Не удалось подключить OpenAI Account.'));
      }
      return;
    }
    if (mode === 'openai_json') {
      if (!rawJson.trim()) { setError('Вставьте JSON с OpenAI Platform API key'); return; }
      try {
        const created = await importOpenAi.mutateAsync({ raw: rawJson.trim() });
        if (created?.id) await testCred.mutateAsync(created.id);
        onDone();
      } catch (err) {
        setError(apiErrorMessage(err, 'Не удалось импортировать API-key JSON. Для ChatGPT/Codex JSON используйте OpenAI Account.'));
      }
      return;
    }
    if (!apiKey.trim()) { setError('Введите API-ключ'); return; }
    if (baseUrl.trim()) meta.base_url = baseUrl.trim();
    if (model.trim()) meta.model = model.trim();
    if (provider === 'timeweb') {
      meta.mode = timewebMode;
      if (timewebMode === 'agent') {
        if (!agentId.trim()) { setError('Для Timeweb agent нужен UUID бота'); return; }
        meta.agent_id = agentId.trim();
      }
      if (timewebMode === 'gateway' && !model.trim()) {
        setError('Для Timeweb AI Gateway укажите model');
        return;
      }
    }
    if (provider === 'custom' && !model.trim()) {
      setError('Для custom OpenAI-compatible укажите model');
      return;
    }
    try {
      const created = await createCred.mutateAsync({
        kind: 'llm',
        provider,
        payload: { api_key: apiKey.trim() },
        meta,
      });
      if (created?.id) await testCred.mutateAsync(created.id);
      onDone();
    } catch (err) {
      setError(apiErrorMessage(err, 'Не удалось добавить ключ. Проверьте правильность.'));
    }
  }

  return (
    <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 12, marginTop: 14, padding: '14px 0 0', borderTop: '1px solid var(--border)' }}>
      <div style={{ fontWeight: 600, fontSize: 14 }}>Добавить AI-ключ</div>
      <div className="input-wrap">
        <LabelWithInfo info="Провайдер определяет формат ключа и дополнительные поля. OpenAI-режимы JSON/Account показываются только для OpenAI.">
          Провайдер
        </LabelWithInfo>
        <select className="input" value={provider} onChange={(e) => setProvider(e.target.value as AiProvider)}>
          {AI_PROVIDER_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>{option.label}</option>
          ))}
        </select>
      </div>
      <div className="tabs" style={{ width: 'fit-content' }}>
        <button type="button" className={mode === 'api_key' ? 'tab on' : 'tab'} onClick={() => setMode('api_key')}>
          API Key
        </button>
        {showOpenAiModes && (
          <>
            <button type="button" className={mode === 'openai_json' ? 'tab on' : 'tab'} onClick={() => setMode('openai_json')}>
              OpenAI API JSON
              <InfoTip text='JSON с Platform API key: {"api_key":"sk-...","model":"gpt-4o-mini"}. Не подходит для accessToken/sessionToken.' />
            </button>
            <button type="button" className={mode === 'openai_account' ? 'tab on' : 'tab'} onClick={() => setMode('openai_account')}>
              OpenAI Account
              <InfoTip text="Codex/ChatGPT account JSON или access token: accessToken, account.id, expires. Это не sk-ключ." />
            </button>
          </>
        )}
      </div>
      {mode === 'openai_account' ? (
        <div className="input-wrap">
          <LabelWithInfo info="Сюда вставляется JSON аккаунта ChatGPT/Codex с accessToken и account.id, либо один access token. Такой JSON работает через OpenAI Account режим.">
            OpenAI Account / Codex JSON
          </LabelWithInfo>
          <textarea
            className="input"
            value={accountToken}
            onChange={(e) => setAccountToken(e.target.value)}
            placeholder='{"accessToken":"...","account":{"id":"..."}}'
            rows={4}
          />
          {deviceInfo ? (
            <div style={{ display: 'grid', gap: 8, color: 'var(--muted)', fontSize: 13 }}>
              <div>Код: <span className="mono" style={{ color: 'var(--ink)' }}>{deviceInfo.user_code}</span></div>
              <a className="link" href={deviceInfo.verification_uri_complete ?? deviceInfo.verification_uri} target="_blank" rel="noopener">
                Открыть OpenAI login
              </a>
              <div>После входа нажмите “Проверить вход”.</div>
            </div>
          ) : (
            <div style={{ color: 'var(--muted)', fontSize: 12.5 }}>
              Вставьте Codex/OpenAI Account JSON или access token. Это не Platform API key.
            </div>
          )}
        </div>
      ) : mode === 'openai_json' ? (
        <div className="input-wrap">
          <LabelWithInfo info='Сюда вставляется только JSON с OpenAI Platform API key, например {"api_key":"sk-...","model":"gpt-4o-mini","base_url":"https://api.openai.com/v1"}. JSON с accessToken надо вставлять во вкладку OpenAI Account.'>
            JSON с OpenAI Platform API key
          </LabelWithInfo>
          <textarea
            className="input"
            value={rawJson}
            onChange={(e) => setRawJson(e.target.value)}
            placeholder='{"api_key":"sk-...","model":"gpt-4o-mini"}'
            rows={7}
            autoFocus
          />
          <div style={{ color: 'var(--muted)', fontSize: 12.5 }}>
            Это только Platform API key из JSON. Для JSON аккаунта ChatGPT/Codex используйте OpenAI Account.
          </div>
        </div>
      ) : (
        <>
      {provider === 'timeweb' && (
        <div className="input-wrap">
          <LabelWithInfo info="Agent использует UUID бота Timeweb. AI Gateway работает без UUID, но требует model.">
            Режим Timeweb
          </LabelWithInfo>
          <select className="input" value={timewebMode} onChange={(e) => setTimewebMode(e.target.value as 'agent' | 'gateway')}>
            <option value="agent">Agent - UUID бота</option>
            <option value="gateway">AI Gateway - model в запросе</option>
          </select>
        </div>
      )}
      <div className="input-wrap">
        <LabelWithInfo info={keyField.help}>{keyField.label}</LabelWithInfo>
        <input
          className="input"
          type="password"
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
          placeholder={keyField.placeholder}
          autoFocus
        />
        <div style={{ color: 'var(--muted)', fontSize: 12.5 }}>{keyField.help}</div>
      </div>
      {provider === 'timeweb' && timewebMode === 'agent' && (
        <div className="input-wrap">
          <LabelWithInfo info="UUID агента Timeweb из кабинета Cloud AI. Нужен только для режима Agent.">
            UUID бота
          </LabelWithInfo>
          <input
            className="input"
            value={agentId}
            onChange={(e) => setAgentId(e.target.value)}
            placeholder="agent_id"
          />
        </div>
      )}
      {(provider === 'custom' || provider === 'timeweb' || provider === 'openai' || provider === 'deepseek') && (
        <div className="input-wrap">
          <LabelWithInfo info="Имя модели, которое backend передаст провайдеру. Для Timeweb Gateway и Custom обязательно.">
            Model
          </LabelWithInfo>
          <input
            className="input"
            value={model}
            onChange={(e) => setModel(e.target.value)}
            placeholder={MODEL_PLACEHOLDER[provider] ?? 'опционально'}
          />
        </div>
      )}
      {(provider === 'custom' || provider === 'openai' || provider === 'deepseek') && (
        <div className="input-wrap">
          <LabelWithInfo info="Base URL нужен для OpenAI-compatible провайдеров и override. Для обычного Anthropic поле не используется.">
            Base URL
          </LabelWithInfo>
          <input
            className="input"
            value={baseUrl}
            onChange={(e) => setBaseUrl(e.target.value)}
            placeholder={BASE_URL_PLACEHOLDER[provider] ?? 'https://provider.example.com/v1'}
          />
        </div>
      )}
        </>
      )}
      {error && <div style={{ color: 'var(--danger)', fontSize: 13 }}>{error}</div>}
      <div style={{ display: 'flex', gap: 10 }}>
        <button type="submit" className="btn btn-primary btn-sm" disabled={createCred.isPending || importOpenAi.isPending || importOpenAiAccount.isPending || testCred.isPending || startOpenAiAccount.isPending || pollOpenAiAccount.isPending}>
          {mode === 'openai_account'
            ? accountToken.trim() ? 'Подключить token' : deviceCode ? 'Проверить вход' : 'Начать вход'
            : createCred.isPending || importOpenAi.isPending || testCred.isPending ? 'Проверка...' : 'Добавить и проверить'}
        </button>
        <button type="button" className="btn btn-ghost btn-sm" onClick={onDone}>Отмена</button>
      </div>
    </form>
  );
}

function AiProviderSection() {
  const { data: credsEnvelope, isLoading } = useCredentials();
  const [showAdd, setShowAdd] = useState(false);

  const llmCreds = (credsEnvelope?.data ?? []).filter((c) => c.kind === 'llm');

  return (
    <div className="card set-card">
      <h2>
        <Lightning size={17} weight="duotone" />
        AI-ключи
      </h2>
      <div className="desc">
        Используются для генерации писем, анализа резюме и скоринга вакансий.
        Секрет хранится зашифрованным; отображается только маска.
      </div>

      {isLoading ? (
        <Skeleton height={60} />
      ) : llmCreds.length === 0 ? (
        <div style={{ color: 'var(--muted)', fontSize: 13, padding: '10px 0' }}>
          AI-ключи не добавлены.
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          {llmCreds.map((c) => (
            <AiKeyRow key={c.id} cred={c} />
          ))}
        </div>
      )}

      {showAdd ? (
        <AddAiKeyForm onDone={() => setShowAdd(false)} />
      ) : (
        <button
          className="btn btn-secondary btn-sm"
          style={{ marginTop: 14 }}
          onClick={() => setShowAdd(true)}
        >
          + Добавить ключ
        </button>
      )}
    </div>
  );
}

function AiLimitSection() {
  const qc = useQueryClient();
  const limitsQ = useQuery({
    queryKey: ['ai', 'limits'],
    queryFn: () => aiApi.limits().then((r) => r.data),
    staleTime: 30_000,
  });
  const updateLimits = useMutation({
    mutationFn: (payload: Parameters<typeof aiApi.updateLimits>[0]) =>
      aiApi.updateLimits(payload).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['ai', 'limits'] });
    },
  });

  const limits = limitsQ.data?.data;

  function patch(field: string, value: number | boolean) {
    updateLimits.mutate({ [field]: value });
  }

  return (
    <div className="card set-card">
      <h2>
        <Lightning size={17} weight="duotone" />
        Лимиты моего AI-ключа
      </h2>
      <div className="desc">
        Эти лимиты работают только когда используется ваш собственный AI-ключ. Платформенные лимиты к нему не применяются.
      </div>

      {limitsQ.isLoading ? (
        <Skeleton height={80} />
      ) : limits ? (
        <>
          {!limits.has_user_llm_key && (
            <div className="hint" style={{ marginBottom: 12 }}>
              Личный AI-ключ не подключён, сейчас используется ключ платформы.
            </div>
          )}
          <div className="set-row">
            <div>
              <div className="lbl">Включить личный лимитер</div>
              <div className="hint">Выключено = без ограничений на вашем ключе</div>
            </div>
            <input
              type="checkbox"
              checked={limits.enabled}
              onChange={(e) => patch('enabled', e.target.checked)}
              disabled={updateLimits.isPending}
            />
          </div>
          {[
            ['daily_calls', 'Вызовов в день', limits.daily_calls],
            ['daily_input_chars', 'Входных символов в день', limits.daily_input_chars],
            ['daily_output_chars', 'Выходных символов в день', limits.daily_output_chars],
          ].map(([field, label, value]) => (
            <div className="set-row" key={field}>
              <div><div className="lbl">{label}</div></div>
              <input
                className="input"
                type="number"
                min={0}
                value={Number(value)}
                onChange={(e) => patch(String(field), Number(e.target.value))}
                disabled={updateLimits.isPending}
                style={{ width: 140 }}
              />
            </div>
          ))}
        </>
      ) : (
        <div className="hint">Не удалось загрузить лимиты.</div>
      )}
    </div>
  );
}

// ─── Theme section ────────────────────────────────────────────────────────────

type ThemeChoice = 'light' | 'dark' | 'auto';

type AiProvider = 'openai' | 'anthropic' | 'deepseek' | 'timeweb' | 'custom';
type AiKeyMode = 'api_key' | 'openai_json' | 'openai_account';

const AI_PROVIDER_OPTIONS: { value: AiProvider; label: string }[] = [
  { value: 'openai', label: 'OpenAI' },
  { value: 'anthropic', label: 'Anthropic' },
  { value: 'deepseek', label: 'DeepSeek' },
  { value: 'timeweb', label: 'Timeweb Cloud' },
  { value: 'custom', label: 'Custom (OpenAI-совместимый)' },
];

const AI_KEY_FIELD: Record<AiProvider, { label: string; placeholder: string; help: string }> = {
  openai: {
    label: 'OpenAI API key',
    placeholder: 'sk-...',
    help: 'Platform API key из platform.openai.com. Для ChatGPT/Codex JSON используйте вкладку OpenAI Account.',
  },
  anthropic: {
    label: 'Anthropic API key',
    placeholder: 'sk-ant-...',
    help: 'Ключ Anthropic Console. Base URL для обычного Anthropic не нужен.',
  },
  deepseek: {
    label: 'DeepSeek API key',
    placeholder: 'sk-...',
    help: 'Ключ DeepSeek для OpenAI-compatible API.',
  },
  timeweb: {
    label: 'Токен Timeweb',
    placeholder: 'Bearer token',
    help: 'Токен Timeweb Cloud AI. Для agent режима нужен UUID бота, для gateway - model.',
  },
  custom: {
    label: 'API key / Bearer token',
    placeholder: 'token',
    help: 'Ключ любого OpenAI-compatible провайдера.',
  },
};

const BASE_URL_PLACEHOLDER: Partial<Record<AiProvider, string>> = {
  openai: 'https://api.openai.com/v1',
  deepseek: 'https://api.deepseek.com/v1',
  custom: 'https://provider.example.com/v1',
};

const MODEL_PLACEHOLDER: Partial<Record<AiProvider, string>> = {
  openai: 'опционально, например gpt-4o-mini',
  deepseek: 'опционально, например deepseek-chat',
  timeweb: 'обязательно для AI Gateway',
  custom: 'обязательно',
};

function InfoTip({ text }: { text: string }) {
  return (
    <span className="info-tip" tabIndex={0} aria-label={text}>
      i
      <span className="info-tip-pop">{text}</span>
    </span>
  );
}

function LabelWithInfo({ children, info }: { children: React.ReactNode; info: string }) {
  return (
    <label className="input-label label-info">
      <span>{children}</span>
      <InfoTip text={info} />
    </label>
  );
}

function ThemeSection() {
  const { theme, setTheme } = useTheme();
  const [choice, setChoice] = useState<ThemeChoice>(() => {
    const stored = localStorage.getItem('jp-theme');
    if (!stored) return 'auto';
    return stored as ThemeChoice;
  });

  function apply(t: ThemeChoice) {
    setChoice(t);
    if (t === 'auto') {
      const sys = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
      setTheme(sys);
      localStorage.removeItem('jp-theme');
    } else {
      setTheme(t);
      localStorage.setItem('jp-theme', t);
    }
  }

  const options: { id: ThemeChoice; label: string; icon: React.ReactNode }[] = [
    { id: 'light', label: 'Светлая', icon: <Sun size={16} weight="duotone" /> },
    { id: 'dark', label: 'Тёмная', icon: <Moon size={16} weight="duotone" /> },
    { id: 'auto', label: 'Системная', icon: <Desktop size={16} weight="duotone" /> },
  ];

  void theme;

  return (
    <div className="card set-card">
      <h2>
        <Sun size={17} weight="duotone" />
        Оформление
      </h2>
      <div className="desc">Тема применяется ко всему кабинету.</div>
      <div className="theme-pick" id="themePick">
        {options.map((o) => (
          <div
            key={o.id}
            className={`tp ${o.id}${choice === o.id ? ' act' : ''}`}
            data-t={o.id}
            onClick={() => apply(o.id)}
            style={{ cursor: 'pointer' }}
          >
            <div className="prev" />
            <div className="tpl">{o.label}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Security section ─────────────────────────────────────────────────────────

function SecuritySection() {
  const [open, setOpen] = useState(false);
  const [cur, setCur] = useState('');
  const [next, setNext] = useState('');
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const { mutate: changePass, isPending } = useChangePassword();

  function submit() {
    setMsg(null);
    changePass(
      { current_password: cur, new_password: next },
      {
        onSuccess: () => {
          setMsg({ ok: true, text: 'Пароль изменён' });
          setCur(''); setNext(''); setOpen(false);
        },
        onError: (err: unknown) => {
          const detail = (err as { response?: { data?: { error?: { message?: string } } } })
            ?.response?.data?.error?.message ?? 'Ошибка';
          setMsg({ ok: false, text: detail });
        },
      },
    );
  }

  return (
    <div className="card set-card">
      <h2>
        <Lock size={17} weight="duotone" />
        Безопасность
      </h2>
      <div className="set-row">
        <div>
          <div className="lbl">Сменить пароль</div>
          {msg && (
            <div className="hint" style={{ color: msg.ok ? 'var(--ok)' : 'var(--danger)' }}>
              {msg.text}
            </div>
          )}
          {!msg && <div className="hint">Введите текущий и новый пароль</div>}
        </div>
        <button className="btn btn-secondary btn-sm ctl" onClick={() => { setOpen((v) => !v); setMsg(null); }}>
          {open ? 'Отмена' : 'Изменить'}
        </button>
      </div>
      {open && (
        <div className="form-grid" style={{ marginTop: 12 }}>
          <div className="input-wrap">
            <label className="input-label">Текущий пароль</label>
            <input className="input" type="password" value={cur} onChange={(e) => setCur(e.target.value)} />
          </div>
          <div className="input-wrap">
            <label className="input-label">Новый пароль</label>
            <input className="input" type="password" value={next} onChange={(e) => setNext(e.target.value)} />
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <button
              className="btn btn-primary btn-sm"
              onClick={submit}
              disabled={isPending || !cur || next.length < 8}
            >
              {isPending ? 'Сохранение...' : 'Сохранить'}
            </button>
          </div>
        </div>
      )}
      <div className="set-row">
        <div>
          <div className="lbl">Активные сессии</div>
          <div className="hint">Управление сессиями появится в следующей версии</div>
        </div>
        <button className="btn btn-ghost btn-sm ctl" disabled>Завершить остальные</button>
      </div>
      <div className="set-row">
        <div>
          <div className="lbl">Выйти из аккаунта</div>
          <div className="hint">На этом устройстве</div>
        </div>
        <a className="btn btn-ghost btn-sm ctl" href="/auth">Выйти</a>
      </div>
    </div>
  );
}

// ─── Account deletion section ─────────────────────────────────────────────────

function DataSection() {
  const [confirmDelete, setConfirmDelete] = useState(false);
  const { mutate: deleteMe, isPending: isDeleting } = useDeleteMe();

  function handleDelete() {
    deleteMe(undefined, {
      onSuccess: () => {
        window.location.href = '/auth';
      },
    });
  }

  return (
    <div className="card set-card danger-zone">
      <h2 style={{ color: 'var(--danger)' }}>
        <Trash size={17} weight="duotone" style={{ stroke: 'var(--danger)' }} />
        Аккаунт
      </h2>
      <div className="desc">Управление вашим аккаунтом.</div>
      <div className="danger-row">
        <div>
          <div className="lbl">Удалить аккаунт</div>
          <div className="hint">Данные удаляются безвозвратно</div>
        </div>
        {confirmDelete ? (
          <div style={{ display: 'flex', gap: 8 }}>
            <button className="btn btn-ghost btn-sm" onClick={() => setConfirmDelete(false)}>Отмена</button>
            <button className="btn btn-danger btn-sm" onClick={handleDelete} disabled={isDeleting}>
              {isDeleting ? 'Удаление...' : 'Подтвердить'}
            </button>
          </div>
        ) : (
          <button className="btn btn-danger btn-sm" onClick={() => setConfirmDelete(true)}>Удалить</button>
        )}
      </div>
    </div>
  );
}

// ─── Root export ─────────────────────────────────────────────────────────────

export function SettingsPage() {
  return (
    <>
      <PageHeader crumb="Аккаунт" title="Настройки" />
      <div className="set-wrap">
        <ProfileSection />
        <AiProviderSection />
        <AiLimitSection />
        <ThemeSection />
        <SecuritySection />
        <DataSection />
      </div>
    </>
  );
}
