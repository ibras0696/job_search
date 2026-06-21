import { Link } from 'react-router-dom';
import {
  CheckCircle,
  XCircle,
  Sun,
  Moon,
  Lock,
} from '@phosphor-icons/react';
import { useTheme } from '@/contexts/ThemeContext';
import {
  useConsents,
  useUpsertConsent,
  useRevokeConsent,
} from '@/lib/hooks/useCompliance';
import type { Consent, ConsentType } from '@/lib/api/compliance';
import { Card, Skeleton } from '@/components/ui';

// PolicyPage - public route (no AppLayout).
// GET  /compliance/consents -> [{consent_type, granted, version, active, granted_at, revoked_at}]
// POST /compliance/consents {consent_type, version, granted}
// POST /compliance/consents/{consent_type}/revoke
// If consents 401, show static policy text + sign-in note; keep legal copy.

// ─── Policy sections ──────────────────────────────────────────────────────────

const POLICY_SECTIONS = [
  { id: 's1', heading: '1. Какие данные мы обрабатываем' },
  { id: 's2', heading: '2. Как данные защищены' },
  { id: 's3', heading: '3. Bring-your-own-keys' },
  { id: 's4', heading: '4. Ваши права по 152-ФЗ' },
  { id: 's5', heading: '5. Легальность авто-откликов' },
];

const CONSENT_VERSION = '1.0';

// ─── Nav bar ──────────────────────────────────────────────────────────────────

function PolicyNav() {
  const { theme, setTheme } = useTheme();

  return (
    <nav className="pol-nav">
      <div className="pol-nav-in">
        <Link to="/" className="pol-brand">
          <span className="mk">
            <svg viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round">
              <path d="M5 19L12 5l7 14M8.5 14h7" />
            </svg>
          </span>
          JobPilot
        </Link>
        <span style={{ flex: 1 }} />
        <button className="tbtn" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')} aria-label="Сменить тему">
          {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
        </button>
        <Link to="/dashboard" className="btn btn-secondary btn-sm">
          В кабинет
        </Link>
      </div>
    </nav>
  );
}

// ─── TOC sidebar ─────────────────────────────────────────────────────────────

function PolicyToc() {
  return (
    <Card className="pol-toc">
      <div className="card-body">
        <h3 className="pol-toc-h mono">Содержание</h3>
        {POLICY_SECTIONS.map((s) => (
          <a key={s.id} href={`#${s.id}`} className="pol-toc-a">
            {s.heading}
          </a>
        ))}
      </div>
    </Card>
  );
}

// ─── Consent labels ───────────────────────────────────────────────────────────

const CONSENT_LABELS: Record<ConsentType, string> = {
  personal_data: 'Обработка персональных данных',
  marketing: 'Маркетинговые коммуникации',
  auto_apply: 'Авто-отклики от моего имени',
};

// ─── Single consent row ───────────────────────────────────────────────────────

function ConsentRow({ consent }: { consent: Consent }) {
  const { mutate: revoke, isPending: revoking } = useRevokeConsent();
  const { mutate: grant, isPending: granting } = useUpsertConsent();

  const isActive = consent.granted && consent.active;

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '10px 0', borderBottom: '1px solid var(--border)' }}>
      <div style={{ flex: 1 }}>
        <div style={{ fontSize: 14, fontWeight: 500 }}>{CONSENT_LABELS[consent.consent_type]}</div>
        {consent.granted_at && (
          <div style={{ fontSize: 12, color: 'var(--muted)', marginTop: 2, fontFamily: "'Geist Mono'" }}>
            {isActive ? `Выдано: ${new Date(consent.granted_at).toLocaleDateString('ru-RU')}` : `Отозвано: ${consent.revoked_at ? new Date(consent.revoked_at).toLocaleDateString('ru-RU') : '-'}`}
          </div>
        )}
      </div>
      {isActive ? (
        <>
          <CheckCircle size={17} weight="fill" color="var(--ok)" />
          <button
            className="btn btn-ghost btn-sm"
            style={{ fontSize: 12 }}
            disabled={revoking}
            onClick={() => revoke(consent.consent_type)}
          >
            {revoking ? 'Отзываю...' : 'Отозвать'}
          </button>
        </>
      ) : (
        <>
          <XCircle size={17} weight="fill" color="var(--muted)" />
          <button
            className="btn btn-secondary btn-sm"
            style={{ fontSize: 12 }}
            disabled={granting}
            onClick={() => grant({ consent_type: consent.consent_type, version: CONSENT_VERSION, granted: true })}
          >
            {granting ? 'Сохраняю...' : 'Дать согласие'}
          </button>
        </>
      )}
    </div>
  );
}

// ─── Consent card ─────────────────────────────────────────────────────────────

function ConsentCard() {
  const { data: resp, isLoading, isError } = useConsents();
  const consents: Consent[] = resp?.data ?? [];
  // Hook must be called unconditionally before any early returns
  const { mutate: grant, isPending: granting } = useUpsertConsent();

  // 401 or other auth error - show sign-in note
  if (isError) {
    return (
      <Card>
        <div className="card-body" style={{ display: 'flex', alignItems: 'flex-start', gap: 10 }}>
          <Lock size={18} style={{ color: 'var(--muted)', flexShrink: 0, marginTop: 2 }} />
          <div>
            <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 4 }}>Управление согласиями</div>
            <p style={{ fontSize: 13, color: 'var(--muted)', lineHeight: 1.5 }}>
              Войдите в кабинет, чтобы просматривать и управлять согласиями на обработку данных.
            </p>
            <Link to="/login" className="btn btn-primary btn-sm" style={{ marginTop: 10, display: 'inline-flex' }}>
              Войти
            </Link>
          </div>
        </div>
      </Card>
    );
  }

  if (isLoading) {
    return (
      <Card>
        <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <Skeleton height={14} width="70%" />
          <Skeleton height={14} width="60%" />
          <Skeleton height={14} width="65%" />
        </div>
      </Card>
    );
  }

  // If no consents returned yet, show all types with "not granted" state so user can grant
  const consentTypes: ConsentType[] = ['personal_data', 'marketing', 'auto_apply'];

  if (consents.length === 0) {
    return (
      <Card>
        <div className="card-body">
          <h3 style={{ fontSize: 15, marginBottom: 12 }}>Управление согласиями</h3>
          {consentTypes.map((ct) => (
            <div key={ct} style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '10px 0', borderBottom: '1px solid var(--border)' }}>
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 14, fontWeight: 500 }}>{CONSENT_LABELS[ct]}</div>
              </div>
              <XCircle size={17} weight="fill" color="var(--muted)" />
              <button
                className="btn btn-secondary btn-sm"
                style={{ fontSize: 12 }}
                disabled={granting}
                onClick={() => grant({ consent_type: ct, version: CONSENT_VERSION, granted: true })}
              >
                Дать согласие
              </button>
            </div>
          ))}
        </div>
      </Card>
    );
  }

  return (
    <Card>
      <div className="card-body">
        <h3 style={{ fontSize: 15, marginBottom: 12 }}>Управление согласиями</h3>
        {consents.map((c) => (
          <ConsentRow key={c.consent_type} consent={c} />
        ))}
      </div>
    </Card>
  );
}

// ─── Policy content ───────────────────────────────────────────────────────────

function PolicyContent() {
  return (
    <article className="pol-main">
      <h1>Политика обработки персональных данных</h1>
      <div className="pol-meta">
        <span className="pol-chip mono">Версия 1.0</span>
        <span className="pol-chip mono">от 01.01.2026</span>
        <span className="pol-chip mono">152-ФЗ</span>
        <span className="pol-chip mono">MIT License</span>
      </div>

      <section className="pol-sec" id="s1">
        <h2>1. Какие данные мы обрабатываем</h2>
        <p>
          JobPilot обрабатывает минимально необходимый объём персональных данных
          для работы автопилота поиска работы:
        </p>
        <ul>
          <li><b>Учётные данные</b> - email и хеш пароля (Argon2, необратимо).</li>
          <li><b>Резюме</b> - структурированные данные и загруженные файлы, которые вы добавляете сами.</li>
          <li><b>Ключи площадок и AI</b> - хранятся в зашифрованном виде (AES-256-GCM), наружу отдаётся только маска.</li>
          <li><b>Данные откликов</b> - вакансии, письма, переписка с работодателями.</li>
        </ul>
      </section>

      <section className="pol-sec" id="s2">
        <h2>2. Как данные защищены</h2>
        <p>
          Пароли хешируются через Argon2 и не подлежат восстановлению.
          Ключи площадок, AI-провайдеров и OAuth-токены шифруются алгоритмом <b>AES-256-GCM</b>;
          мастер-ключ хранится в переменных окружения, а не в базе.
        </p>
        <p>
          Все значимые действия фиксируются в журнале аудита с correlation-id.
          Для дедупликации без чтения данных используется отдельный хеш-индекс.
        </p>
      </section>

      <section className="pol-sec" id="s3">
        <h2>3. Bring-your-own-keys</h2>
        <p>
          Платформа не предоставляет собственных ключей площадок или AI.
          Вы подключаете свои ключи через интерфейс - они остаются под вашим контролем
          и используются только от вашего имени.
        </p>
      </section>

      <section className="pol-sec" id="s4">
        <h2>4. Ваши права по 152-ФЗ</h2>
        <p>В соответствии с Федеральным законом N152-ФЗ вы имеете право:</p>
        <ul>
          <li>Получить <b>экспорт</b> всех ваших персональных данных в машиночитаемом формате.</li>
          <li>Запросить <b>удаление или анонимизацию</b> аккаунта и связанных данных.</li>
          <li><b>Отозвать согласие</b> на обработку в любой момент.</li>
        </ul>
        <p>Запросы выполняются через раздел «Настройки» и фиксируются в аудите.</p>
      </section>

      <section className="pol-sec" id="s5">
        <h2>5. Легальность авто-откликов</h2>
        <p>
          Авто-отклик отправляется только через официальный API площадок, где это разрешено
          правилами (hh.ru, SuperJob). Контур парсинга по умолчанию выключен и используется
          на ваш риск.
        </p>
      </section>
    </article>
  );
}

// ─── Root page ────────────────────────────────────────────────────────────────

export function PolicyPage() {
  return (
    <div className="pol-page">
      <PolicyNav />
      <div className="pol-wrap">
        <PolicyContent />
        <aside className="pol-aside">
          <ConsentCard />
          <PolicyToc />
        </aside>
      </div>
    </div>
  );
}
