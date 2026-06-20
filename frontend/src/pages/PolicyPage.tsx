import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle,
  DownloadSimple,
  Trash,
  Sun,
  Moon,
} from '@phosphor-icons/react';
import { useTheme } from '@/contexts/ThemeContext';
import { usePolicy, useRequestExport, useRequestErase } from '@/lib/hooks/useCompliance';
import { Card, Skeleton } from '@/components/ui';

// PolicyPage - 1:1 with design/app/policy.html (TZ section 22.1).
// Policy text: GET /api/v1/compliance/policy (real endpoint via usePolicy).
// Consent status: MOCK-MOCK (no session-consent endpoint yet - will use GET /api/v1/compliance/consents).
// Export / erase: POST /api/v1/compliance/export and /compliance/erase (real endpoints).

// MOCK-MOCK: consent record shown in sidebar - replace with GET /api/v1/compliance/consents
const MOCK_MOCK_consent = {
  version: 'v3',
  date: '12.06.2026, 12:05',
};

// ─── Policy sections ────────────────────────────────────────────────────────

const POLICY_SECTIONS = [
  { id: 's1', heading: '1. Какие данные мы обрабатываем' },
  { id: 's2', heading: '2. Как данные защищены' },
  { id: 's3', heading: '3. Bring-your-own-keys' },
  { id: 's4', heading: '4. Ваши права по 152-ФЗ' },
  { id: 's5', heading: '5. Легальность авто-откликов' },
];

// ─── Nav bar ──────────────────────────────────────────────────────────────────

function PolicyNav() {
  const { theme, setTheme } = useTheme();

  function toggleTheme() {
    setTheme(theme === 'dark' ? 'light' : 'dark');
  }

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
        <button className="tbtn" onClick={toggleTheme} aria-label="Сменить тему">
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

// ─── Consent card ─────────────────────────────────────────────────────────────

function ConsentCard() {
  return (
    // MOCK-MOCK: consent status - replace with GET /api/v1/compliance/consents
    <Card data-mock="MOCK-MOCK">
      <div className="pol-consent" style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '18px 20px' }}>
        <div className="pol-consent-ic">
          <CheckCircle size={19} weight="fill" color="var(--ok)" />
        </div>
        <div>
          <div className="pol-consent-ct">Согласие получено</div>
          <div className="pol-consent-cd mono">{MOCK_MOCK_consent.version} - {MOCK_MOCK_consent.date}</div>
        </div>
      </div>
    </Card>
  );
}

// ─── Rights card ──────────────────────────────────────────────────────────────

function RightsCard() {
  const { mutate: doExport, isPending: exporting, isSuccess: exported } = useRequestExport();
  const { mutate: doErase, isPending: erasing } = useRequestErase();
  const [eraseConfirm, setEraseConfirm] = useState(false);

  function handleErase() {
    if (!eraseConfirm) {
      setEraseConfirm(true);
      return;
    }
    doErase();
    setEraseConfirm(false);
  }

  return (
    <Card>
      <div className="card-body">
        <h3 style={{ fontSize: 15, marginBottom: 6 }}>Управление данными</h3>
        <p style={{ fontSize: 12.5, color: 'var(--muted)', marginBottom: 14, lineHeight: 1.5 }}>
          Выгрузите или удалите свои персональные данные в любой момент.
        </p>
        <button
          className="btn btn-secondary btn-sm"
          style={{ width: '100%', justifyContent: 'center', marginBottom: 8 }}
          onClick={() => doExport()}
          disabled={exporting || exported}
        >
          <DownloadSimple size={15} />
          {exported ? 'Запрос отправлен' : exporting ? 'Запрашиваю...' : 'Экспорт данных'}
        </button>
        <button
          className={`btn btn-sm ${eraseConfirm ? 'btn-danger' : 'btn-ghost'}`}
          style={{ width: '100%', justifyContent: 'center' }}
          onClick={handleErase}
          disabled={erasing}
        >
          <Trash size={15} />
          {erasing ? 'Удаляю...' : eraseConfirm ? 'Подтвердить удаление' : 'Удалить аккаунт'}
        </button>
        {eraseConfirm && (
          <p style={{ fontSize: 12, color: 'var(--danger)', marginTop: 8, lineHeight: 1.4 }}>
            Нажмите ещё раз для подтверждения. Это действие необратимо.
          </p>
        )}
      </div>
    </Card>
  );
}

// ─── Policy content ───────────────────────────────────────────────────────────

function PolicyContent() {
  const { data: resp, isLoading } = usePolicy();
  const policy = resp?.data ?? null;

  // Version / date from API or fallback MOCK-MOCK
  // MOCK-MOCK: meta badges - replace with real policy.version and policy.effective_date
  const version = policy?.version ?? 'v3';
  const effectiveDate = policy?.effective_date ?? '12.06.2026';

  return (
    <article className="pol-main">
      <h1>Политика обработки персональных данных</h1>
      <div className="pol-meta">
        <span className="pol-chip mono">Версия {version}</span>
        <span className="pol-chip mono">от {effectiveDate}</span>
        <span className="pol-chip mono">152-ФЗ</span>
        <span className="pol-chip mono">MIT License</span>
      </div>

      {isLoading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {[180, 120, 90, 150, 100].map((h, i) => <Skeleton key={i} height={h} style={{ borderRadius: 8 }} />)}
        </div>
      ) : (
        <>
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
        </>
      )}
    </article>
  );
}

// ─── Root page ───────────────────────────────────────────────────────────────

export function PolicyPage() {
  return (
    <div className="pol-page">
      <PolicyNav />
      <div className="pol-wrap">
        <PolicyContent />
        <aside className="pol-aside">
          <ConsentCard />
          <PolicyToc />
          <RightsCard />
        </aside>
      </div>
    </div>
  );
}
