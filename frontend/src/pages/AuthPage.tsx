import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { authApi, mapUser } from '@/lib/api/auth';
import { useAuth } from '@/contexts/AuthContext';
import { Button, Input } from '@/components/ui';
import { cn } from '@/components/ui/cn';

// ─── Auth page: login / register / pending - 1:1 with design/app/auth.html ───
// Theme toggle writes to localStorage + document.documentElement.dataset.theme
// exactly as the design HTML does.

type Mode = 'login' | 'register' | 'pending';

// Current privacy-policy version the backend accepts (auth/domain/rules.py
// CURRENT_POLICY_VERSION). Registration is rejected with consent_required if it
// does not match.
const CONSENT_VERSION = '1.0';

// Surface the backend's error envelope. axios rejects on 4xx, so a failed
// login/register lands in catch with the real message on err.response; only a
// true network failure (no response) is genuinely "server unavailable".
function authErrorMessage(e: unknown, fallback: string): string {
  const resp = (e as { response?: { data?: { error?: { message?: string } | null } } })?.response;
  if (!resp) return 'Сервер недоступен. Попробуйте позже.';
  return resp.data?.error?.message ?? fallback;
}

// ─── SVG icon helpers (inline, matching the design SVGs exactly) ─────────────

function IconArrow() {
  return (
    <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
      <path d="M5 12h14M13 6l6 6-6 6" />
    </svg>
  );
}

function IconCheck() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round">
      <path d="M5 12l5 5L20 7" />
    </svg>
  );
}

function IconClock() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </svg>
  );
}

function IconWarn() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="9" />
      <path d="M12 8v4M12 16h.01" />
    </svg>
  );
}

// ─── Checkbox component matching the design's .checkbox markup ────────────────

function Checkbox({
  checked,
  onChange,
  children,
  alignStart,
}: {
  checked: boolean;
  onChange: (v: boolean) => void;
  children: React.ReactNode;
  alignStart?: boolean;
}) {
  return (
    <label
      className="checkbox"
      style={{ alignItems: alignStart ? 'flex-start' : 'center', fontSize: alignStart ? 13 : undefined, lineHeight: alignStart ? 1.5 : undefined }}
    >
      <input
        type="checkbox"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        style={{ position: 'absolute', opacity: 0 }}
      />
      <span className="cbox" style={{ marginTop: alignStart ? 1 : undefined }}>
        <svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
          <path d="M5 12l5 5L20 7" />
        </svg>
      </span>
      <span>{children}</span>
    </label>
  );
}

// ─── ThemeToggle fixed top-right (matches auth.html position) ─────────────────

function ThemeToggle() {
  function toggle() {
    const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem('jp-theme', next); } catch { /* storage unavailable */ }
  }
  return (
    <button className="tbtn top-theme" onClick={toggle} aria-label="Сменить тему" style={{ position: 'fixed', top: 18, right: 18, zIndex: 5 }}>
      <svg className="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
        <circle cx="12" cy="12" r="4.5" />
        <path d="M12 2v2M12 20v2M4 12H2M22 12h-2M5 5l1.5 1.5M17.5 17.5L19 19M19 5l-1.5 1.5M6.5 17.5L5 19" />
      </svg>
      <svg className="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
        <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z" />
      </svg>
    </button>
  );
}

// ─── Brand panel (left half of split layout) ─────────────────────────────────

function BrandPanel() {
  return (
    <aside className="auth-brand">
      <div className="glow" />
      <a className="ab-logo" href="/">
        <span className="mk">
          <svg viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
            <path d="M5 19L12 5l7 14M8.5 14h7" />
          </svg>
        </span>
        JobPilot
      </a>
      <div className="ab-mid">
        <h2>Автопилот поиска работы для IT</h2>
        <p>Подключаешь свои ключи, загружаешь резюме, а дальше система ищет вакансии и шлёт отклики за тебя.</p>
        <div className="ab-points">
          {[
            'Авто-отклики через официальный API площадок',
            'Свой AI-ключ: OpenAI, Claude, DeepSeek',
            'Open-source, без подписок и биллинга',
          ].map((text) => (
            <div key={text} className="ab-pt">
              <span className="ck"><IconCheck /></span>
              {text}
            </div>
          ))}
        </div>
      </div>
      <div className="ab-foot">© 2026 JobPilot · MIT License</div>
    </aside>
  );
}

// ─── Alert component ──────────────────────────────────────────────────────────

function Alert({ type, children }: { type: 'warn' | 'err'; children: React.ReactNode }) {
  return (
    <div className={cn('alert', type === 'warn' ? 'alert-warn' : 'alert-err')}>
      <IconWarn />
      <span>{children}</span>
    </div>
  );
}

// ─── Login form view ─────────────────────────────────────────────────────────

function LoginView() {
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [remember, setRemember] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await authApi.login({ email, password, remember });
      if (res.data.ok && res.data.data) {
        const u = mapUser(res.data.data.user);
        setUser(u);
        // Superadmins land in the admin area, seekers on their dashboard.
        navigate(u.role === 'superadmin' ? '/admin/moderation' : '/dashboard', { replace: true });
      } else {
        setError(res.data.error?.message ?? 'Ошибка входа');
      }
    } catch (e) {
      setError(authErrorMessage(e, 'Ошибка входа'));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <h1 className="auth-h">С возвращением</h1>
      <p className="auth-sub">Войдите, чтобы продолжить автопилот.</p>
      <form className="form" onSubmit={handleSubmit}>
        {error && <Alert type="err">{error}</Alert>}
        <Input label="Email" type="email" placeholder="you@example.com" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        <Input label="Пароль" type="password" placeholder="••••••••" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        <div className="form-row">
          <Checkbox checked={remember} onChange={setRemember}>Запомнить меня</Checkbox>
          <a className="link" href="#">Забыли пароль?</a>
        </div>
        <Button type="submit" size="lg" disabled={loading} className="form-btn" style={{ justifyContent: 'center', marginTop: 4 }}
          trailingIcon={<IconArrow />}>
          {loading ? 'Вход...' : 'Войти'}
        </Button>
      </form>
    </div>
  );
}

// ─── Register form view ───────────────────────────────────────────────────────

function RegisterView({ onRegistered }: { onRegistered: () => void }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [password2, setPassword2] = useState('');
  const [consent, setConsent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (password !== password2) { setError('Пароли не совпадают'); return; }
    if (!consent) { setError('Необходимо согласие с политикой ПДн'); return; }
    setLoading(true);
    setError(null);
    try {
      const res = await authApi.register({ email, password, consentVersion: CONSENT_VERSION });
      if (res.data.ok) {
        onRegistered();
      } else {
        setError(res.data.error?.message ?? 'Ошибка регистрации');
      }
    } catch (e) {
      setError(authErrorMessage(e, 'Ошибка регистрации'));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <h1 className="auth-h">Создать аккаунт</h1>
      <p className="auth-sub">Регистрация проходит модерацию - это быстро.</p>
      <form className="form" onSubmit={handleSubmit}>
        {error && <Alert type="err">{error}</Alert>}
        <Input label="Email" type="email" placeholder="you@example.com" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        <Input label="Пароль" type="password" placeholder="минимум 8 символов" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
        <Input label="Повторите пароль" type="password" placeholder="••••••••" autoComplete="new-password" value={password2} onChange={(e) => setPassword2(e.target.value)} required />
        <Checkbox checked={consent} onChange={setConsent} alignStart>
          Согласен с{' '}
          <a href="/policy" className="link">политикой обработки ПДн</a>
          {' '}(152-ФЗ, ред. v3 от 12.06.2026)
        </Checkbox>
        <Button type="submit" size="lg" disabled={loading} style={{ justifyContent: 'center', marginTop: 4 }}
          trailingIcon={<IconArrow />}>
          {loading ? 'Создаём...' : 'Создать аккаунт'}
        </Button>
      </form>
    </div>
  );
}

// ─── Pending view (after registration) ───────────────────────────────────────

function PendingView({ onBack }: { onBack: () => void }) {
  return (
    <div className="pending">
      <span className="ic"><IconClock /></span>
      <h3>Аккаунт на модерации</h3>
      <p>Заявка отправлена. Суперадмин одобрит её в ближайшее время - придёт уведомление на email.</p>
      <Button variant="secondary" onClick={onBack}>Вернуться ко входу</Button>
    </div>
  );
}

// ─── Auth switch (Вход / Регистрация tabs) ────────────────────────────────────

function AuthSwitch({ mode, onChange }: { mode: 'login' | 'register'; onChange: (m: 'login' | 'register') => void }) {
  return (
    <div className="auth-switch">
      <button className={cn(mode === 'login' && 'act')} onClick={() => onChange('login')}>Вход</button>
      <button className={cn(mode === 'register' && 'act')} onClick={() => onChange('register')}>Регистрация</button>
    </div>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function AuthPage() {
  const [mode, setMode] = useState<Mode>('login');

  function handleRegistered() {
    setMode('pending');
  }

  function handleBackToLogin() {
    setMode('login');
  }

  return (
    <>
      <ThemeToggle />
      <div className="auth-wrap">
        <BrandPanel />
        <main className="auth-form-panel">
          <div className="auth-card">
            {mode !== 'pending' && (
              <AuthSwitch
                mode={mode as 'login' | 'register'}
                onChange={setMode}
              />
            )}
            {mode === 'login' && <LoginView />}
            {mode === 'register' && <RegisterView onRegistered={handleRegistered} />}
            {mode === 'pending' && <PendingView onBack={handleBackToLogin} />}
          </div>
        </main>
      </div>
    </>
  );
}
