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
import { useCredentials } from '@/lib/hooks/useCredentials';

// SettingsPage - 1:1 with design/app/settings.html (TZ §22).
// Profile: GET/PATCH /api/v1/users/me (real).
// AI provider: from GET /api/v1/credentials (real, via useCredentials).
// Theme: ThemeContext (local).
// Security: MOCK-MOCK (no session/password endpoints in this sprint).
// Data 152-FZ: MOCK-MOCK (compliance module stub).

// ─── Profile section ──────────────────────────────────────────────────────────

function ProfileSection() {
  const { user } = useAuth();
  const { data: meData, isLoading } = useMe();
  const { mutate: updateMe, isPending: isSaving } = useUpdateMe();

  const [displayName, setDisplayName] = useState('');
  const [email, setEmail] = useState('');
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    const name = meData?.data?.displayName ?? user?.displayName ?? '';
    const em = meData?.data?.email ?? user?.email ?? '';
    setDisplayName(name);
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
    : 'ИА';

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
              {/* MOCK-MOCK: avatar upload - replace with POST /api/v1/users/me/avatar */}
              <div className="ch" data-mock="MOCK-MOCK" style={{ fontSize: 13, color: 'var(--accent)', fontWeight: 500, cursor: 'pointer' }}>
                Сменить фото MOCK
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

// ─── AI provider section ───────────────────────────────────────────────────────

function AiProviderSection() {
  const { data: creds } = useCredentials();
  const llmCreds = (creds?.data ?? []).filter((c) => c.kind === 'llm');

  return (
    <div className="card set-card">
      <h2>
        <Lightning size={17} weight="duotone" />
        AI-провайдер по умолчанию
      </h2>
      <div className="desc">
        Используется для генерации писем, разбора и скоринга. Ключи добавляются в разделе{' '}
        <a href="/sources" style={{ color: 'var(--accent)', fontWeight: 500 }}>«Источники»</a>.
      </div>
      <div className="input-wrap">
        <label className="input-label">Провайдер</label>
        <select className="input">
          {llmCreds.length > 0 ? (
            llmCreds.map((c) => (
              <option key={c.id} value={c.id}>
                {c.provider}
                {c.meta.model ? ` · ${c.meta.model}` : ''}
                {' '}
                {c.isValid ? '(подключён)' : '(проверьте ключ)'}
              </option>
            ))
          ) : (
            <>
              {/* MOCK-MOCK: provider list - replaces with real LLM credentials from GET /api/v1/credentials */}
              <option data-mock="MOCK-MOCK">OpenAI - gpt-4o (не подключён) MOCK</option>
              <option data-mock="MOCK-MOCK">Anthropic - Claude Opus (не подключён) MOCK</option>
              <option data-mock="MOCK-MOCK">DeepSeek (не подключён) MOCK</option>
            </>
          )}
        </select>
      </div>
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
      {/* MOCK-MOCK: password change - replace with POST /api/v1/auth/change-password */}
      <div className="set-row" data-mock="MOCK-MOCK">
        <div>
          <div className="lbl">Сменить пароль</div>
          {/* MOCK-MOCK: last changed date from GET /api/v1/users/me */}
          <div className="hint">Последняя смена 2 месяца назад MOCK</div>
        </div>
        <button className="btn btn-secondary btn-sm ctl">Изменить</button>
      </div>
      {/* MOCK-MOCK: active sessions - replace with GET /api/v1/auth/sessions */}
      <div className="set-row" data-mock="MOCK-MOCK">
        <div>
          <div className="lbl">Активные сессии</div>
          <div className="hint">MOCK - данные из GET /api/v1/auth/sessions</div>
        </div>
        <button className="btn btn-ghost btn-sm ctl">Завершить остальные</button>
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
      {/* MOCK-MOCK: data export - replace with GET /api/v1/compliance/export */}
      <div className="danger-row" data-mock="MOCK-MOCK">
        <div>
          <div className="lbl">Экспорт данных</div>
          <div className="hint">Выгрузка всех ваших ПДн в JSON</div>
        </div>
        <button className="btn btn-secondary btn-sm">Запросить экспорт MOCK</button>
      </div>
      {/* MOCK-MOCK: consent log - replace with GET /api/v1/compliance/consents */}
      <div className="danger-row" data-mock="MOCK-MOCK">
        <div>
          <div className="lbl">Журнал согласий</div>
          <div className="hint">152-ФЗ - политика v3 от 12.06.2026 MOCK</div>
        </div>
        <a className="btn btn-ghost btn-sm" href="/policy">Открыть</a>
      </div>
      {/* MOCK-MOCK: account deletion - replace with DELETE /api/v1/users/me */}
      <div className="danger-row" data-mock="MOCK-MOCK">
        <div>
          <div className="lbl">Удалить аккаунт</div>
          <div className="hint">Данные анонимизируются безвозвратно</div>
        </div>
        <button className="btn btn-danger btn-sm">Удалить MOCK</button>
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
