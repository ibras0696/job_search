import { useState, useEffect } from 'react';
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
import { useMe, useUpdateMe } from '@/lib/hooks/useSettings';
import { useCredentials, useCreateCredential, useDeleteCredential, useTestCredential } from '@/lib/hooks/useCredentials';
import type { Credential } from '@/lib/api/credentials';

// SettingsPage - wired to real endpoints per API_CONTRACT.md.
// Profile: GET/PATCH /api/v1/users/me (real).
// AI keys: GET/POST/DELETE/test /api/v1/credentials filtered kind=='llm' (real).
// Theme: ThemeContext (local).
// Security: MOCK-MOCK (no session/password endpoints exist).
// Data / 152-FZ: MOCK-MOCK (compliance module stub, no /compliance/export endpoint).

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
  const [provider, setProvider] = useState('openai');
  const [apiKey, setApiKey] = useState('');
  const [error, setError] = useState('');

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError('');
    if (!apiKey.trim()) { setError('Введите API-ключ'); return; }
    try {
      await createCred.mutateAsync({
        kind: 'llm',
        provider,
        payload: { api_key: apiKey.trim() },
      });
      onDone();
    } catch {
      setError('Не удалось добавить ключ. Проверьте правильность.');
    }
  }

  return (
    <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 12, marginTop: 14, padding: '14px 0 0', borderTop: '1px solid var(--border)' }}>
      <div style={{ fontWeight: 600, fontSize: 14 }}>Добавить AI-ключ</div>
      <div className="input-wrap">
        <label className="input-label">Провайдер</label>
        <select className="input" value={provider} onChange={(e) => setProvider(e.target.value)}>
          <option value="openai">OpenAI</option>
          <option value="anthropic">Anthropic</option>
          <option value="deepseek">DeepSeek</option>
          <option value="timeweb">Timeweb Cloud</option>
          <option value="custom">Custom (OpenAI-совместимый)</option>
        </select>
      </div>
      <div className="input-wrap">
        <label className="input-label">API Key</label>
        <input
          className="input"
          type="password"
          value={apiKey}
          onChange={(e) => setApiKey(e.target.value)}
          placeholder="sk-..."
          autoFocus
        />
      </div>
      {error && <div style={{ color: 'var(--danger)', fontSize: 13 }}>{error}</div>}
      <div style={{ display: 'flex', gap: 10 }}>
        <button type="submit" className="btn btn-primary btn-sm" disabled={createCred.isPending}>
          {createCred.isPending ? 'Сохранение...' : 'Добавить и проверить'}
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

// ─── Theme section ────────────────────────────────────────────────────────────

type ThemeChoice = 'light' | 'dark' | 'auto';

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
  return (
    <div className="card set-card">
      <h2>
        <Lock size={17} weight="duotone" />
        Безопасность
      </h2>
      {/* MOCK-MOCK: password change - no POST /api/v1/auth/change-password endpoint exists */}
      <div className="set-row" data-mock="MOCK-MOCK">
        <div>
          <div className="lbl">Сменить пароль</div>
          <div className="hint">Функция в разработке</div>
        </div>
        <button className="btn btn-secondary btn-sm ctl" disabled>Изменить</button>
      </div>
      {/* MOCK-MOCK: active sessions - no GET /api/v1/auth/sessions endpoint exists */}
      <div className="set-row" data-mock="MOCK-MOCK">
        <div>
          <div className="lbl">Активные сессии</div>
          <div className="hint">Функция в разработке</div>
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

// ─── Data / 152-FZ section ────────────────────────────────────────────────────

function DataSection() {
  return (
    <div className="card set-card danger-zone">
      <h2 style={{ color: 'var(--danger)' }}>
        <Trash size={17} weight="duotone" style={{ stroke: 'var(--danger)' }} />
        Данные и 152-ФЗ
      </h2>
      <div className="desc">Ваши права на персональные данные. Действия фиксируются в аудите.</div>
      {/* MOCK-MOCK: data export - no GET /api/v1/compliance/export endpoint exists */}
      <div className="danger-row" data-mock="MOCK-MOCK">
        <div>
          <div className="lbl">Экспорт данных</div>
          <div className="hint">Функция в разработке</div>
        </div>
        <button className="btn btn-secondary btn-sm" disabled>Запросить экспорт</button>
      </div>
      {/* MOCK-MOCK: consent log - GET /compliance/consents exists but not wired here */}
      <div className="danger-row" data-mock="MOCK-MOCK">
        <div>
          <div className="lbl">Журнал согласий</div>
          <div className="hint">152-ФЗ</div>
        </div>
        <a className="btn btn-ghost btn-sm" href="/policy">Открыть</a>
      </div>
      {/* MOCK-MOCK: account deletion - no DELETE /api/v1/users/me endpoint exists */}
      <div className="danger-row" data-mock="MOCK-MOCK">
        <div>
          <div className="lbl">Удалить аккаунт</div>
          <div className="hint">Данные анонимизируются безвозвратно</div>
        </div>
        <button className="btn btn-danger btn-sm" disabled>Удалить</button>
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
        <ThemeSection />
        <SecuritySection />
        <DataSection />
      </div>
    </>
  );
}
