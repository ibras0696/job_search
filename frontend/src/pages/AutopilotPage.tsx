import { useState } from 'react';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Card, Score, Toggle } from '@/components/ui';

// ─── AutopilotPage - 1:1 with design/app/autopilot.html (TZ §22) ─────────────
// All numeric data is MOCK-MOCK (TZ §23). Endpoints listed per block.

// ─── MOCK-MOCK: autopilot status - replace with GET /api/v1/applications/auto/status ─
const MOCK_MOCK_status = {
  active: true,
  sentToday: 12,
  dailyLimit: 30,
  nextBatchMin: 18,
};

// ─── MOCK-MOCK: vacancy candidates under current filter - replace with GET /api/v1/search/results ─
type ScoreTier = 'high' | 'mid' | 'low';

interface CandidateVacancy {
  initials: string;
  bg: string;
  title: string;
  company: string;
  score: number;
  tier: ScoreTier;
}

const MOCK_MOCK_candidates: CandidateVacancy[] = [
  { initials: 'YD', bg: '#5b3df5', title: 'Senior Python Dev', company: 'Яндекс', score: 94, tier: 'high' },
  { initials: 'AV', bg: '#0a7c3f', title: 'Backend Engineer', company: 'Avito', score: 88, tier: 'high' },
  { initials: 'TN', bg: '#ff6a00', title: 'Python Engineer', company: 'Tinkoff', score: 82, tier: 'high' },
  { initials: 'OZ', bg: '#d6001c', title: 'Python Developer', company: 'Ozon', score: 71, tier: 'mid' },
];

// ─── MOCK-MOCK: dispatch log - replace with GET /api/v1/applications/auto/log ─
type LogStatus = 'ok' | 'q' | 'er';

interface LogItem {
  status: LogStatus;
  text: string;
  time: string;
}

const MOCK_MOCK_log: LogItem[] = [
  { status: 'ok', text: 'Отправлен в Тинькофф', time: '14:32' },
  { status: 'ok', text: 'Отправлен в Ozon', time: '14:21' },
  { status: 'q', text: 'В очереди: Авито', time: 'через 18м' },
  { status: 'er', text: 'Пропущен дубль', time: '14:05' },
];

// ─── MOCK-MOCK: tech stack options - replace with user profile skills ─────────
const ALL_STACK = ['Python', 'FastAPI', 'PostgreSQL', 'Go', 'Docker', 'Celery'];
const DEFAULT_ON = new Set(['Python', 'FastAPI', 'PostgreSQL']);

// ─── MOCK-MOCK: sources with can_apply - replace with GET /api/v1/sources ────
interface SourceOption {
  id: string;
  label: string;
  enabled: boolean;
  readOnly?: boolean;
  note?: string;
}

const MOCK_MOCK_sources: SourceOption[] = [
  { id: 'hh', label: 'hh.ru', enabled: true },
  { id: 'superjob', label: 'SuperJob', enabled: true },
  { id: 'avito', label: 'Avito', enabled: false, readOnly: true, note: 'read-only' },
];

// ─── SVG icons ────────────────────────────────────────────────────────────────

function IconFilter() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <path d="M4 6h16M7 12h10M10 18h4" />
    </svg>
  );
}

function IconGlobe() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <path d="M21 12.2A9 9 0 1 0 12 21" />
      <circle cx="12" cy="12" r="3" />
    </svg>
  );
}

function IconClock() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </svg>
  );
}

function IconMail() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M4 6h16v12H4z" />
      <path d="M4 7l8 6 8-6" />
    </svg>
  );
}

function IconRepeat() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
      <path d="M3 3v5h5" />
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

function IconCheck() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M5 12l5 5L20 7" />
    </svg>
  );
}

function IconInfo() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <circle cx="12" cy="12" r="9" />
      <path d="M12 8v4M12 16h.01" />
    </svg>
  );
}

// ─── Status banner ────────────────────────────────────────────────────────────

function ApBanner({ active, onToggle }: { active: boolean; onToggle: (v: boolean) => void }) {
  return (
    <Card className="ap-banner">
      <span className="ap-ic">
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="#fff"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          style={{ width: 24, height: 24 }}
        >
          <path d="M13 3L4 14h7l-1 7 10-12h-7l0-6Z" />
        </svg>
      </span>
      <div>
        <div className="ap-t">Автопилот {active ? 'активен' : 'выключен'}</div>
        {/* MOCK-MOCK: sentToday/dailyLimit/nextBatchMin from GET /api/v1/applications/auto/status */}
        <div className="ap-d">
          {MOCK_MOCK_status.sentToday} из {MOCK_MOCK_status.dailyLimit} откликов сегодня - следующая пачка через {MOCK_MOCK_status.nextBatchMin} мин
        </div>
      </div>
      <span style={{ flex: 1 }} />
      <span style={{ fontSize: 13, color: 'var(--muted)' }}>Пауза</span>
      {/* MOCK-MOCK: toggle wires to PATCH /api/v1/applications/auto/settings */}
      <Toggle checked={active} onChange={onToggle} ariaLabel="Переключить автопилот" />
    </Card>
  );
}

// ─── Filter config card ───────────────────────────────────────────────────────

function FilterCard() {
  // MOCK-MOCK: filter values from GET /api/v1/applications/auto/settings
  const [role, setRole] = useState('Backend Engineer');
  const [salary, setSalary] = useState('200000');
  const [remoteOnly, setRemoteOnly] = useState(true);
  const [activeStack, setActiveStack] = useState<Set<string>>(new Set(DEFAULT_ON));

  function toggleChip(chip: string) {
    setActiveStack((prev) => {
      const next = new Set(prev);
      if (next.has(chip)) next.delete(chip);
      else next.add(chip);
      return next;
    });
  }

  return (
    <Card className="cfg">
      <h2>
        <IconFilter />
        Фильтр вакансий
      </h2>
      <div className="desc">Автопилот откликается только на вакансии под эти критерии.</div>
      <div className="form-grid2">
        <div className="input-wrap">
          <label className="input-label">Роль</label>
          <input className="input" value={role} onChange={(e) => setRole(e.target.value)} />
        </div>
        <div className="input-wrap">
          <label className="input-label">Зарплата от, руб.</label>
          <input className="input" value={salary} onChange={(e) => setSalary(e.target.value)} />
        </div>
      </div>
      <div className="input-wrap" style={{ marginTop: 14 }}>
        <label className="input-label">Стек</label>
        <div className="stack-chips">
          {ALL_STACK.map((chip) => (
            <span
              key={chip}
              className={`schip${activeStack.has(chip) ? ' on' : ''}`}
              onClick={() => toggleChip(chip)}
              role="checkbox"
              aria-checked={activeStack.has(chip)}
              tabIndex={0}
              onKeyDown={(e) => e.key === 'Enter' && toggleChip(chip)}
            >
              {chip}
            </span>
          ))}
        </div>
      </div>
      <div className="set-row" style={{ marginTop: 8 }}>
        <div>
          <div className="lbl">Только удалёнка</div>
        </div>
        <Toggle checked={remoteOnly} onChange={setRemoteOnly} ariaLabel="Только удалённая работа" />
      </div>
    </Card>
  );
}

// ─── Sources card ─────────────────────────────────────────────────────────────

function SourcesCard() {
  const [sources, setSources] = useState(MOCK_MOCK_sources);

  function toggleSource(id: string) {
    setSources((prev) =>
      prev.map((s) => (s.id === id && !s.readOnly ? { ...s, enabled: !s.enabled } : s)),
    );
  }

  return (
    <Card className="cfg">
      <h2>
        <IconGlobe />
        Площадки для откликов
      </h2>
      <div className="desc">Доступны только источники с официальным API (can_apply).</div>
      <div className="src-row">
        {sources.map((src) => (
          <label
            key={src.id}
            className={`src-opt${src.enabled ? ' on' : ''}`}
            style={src.readOnly ? { opacity: 0.55, cursor: 'not-allowed' } : undefined}
          >
            <input
              type="checkbox"
              style={{ position: 'absolute', opacity: 0 }}
              checked={src.enabled}
              disabled={src.readOnly}
              onChange={() => toggleSource(src.id)}
            />
            <span className="cbox">
              {src.enabled && (
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="#fff"
                  strokeWidth="3"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  style={{ width: 10, height: 10 }}
                >
                  <path d="M5 12l5 5L20 7" />
                </svg>
              )}
            </span>
            {src.label}
            {src.note && (
              <span style={{ fontFamily: "'Geist Mono'", fontSize: 10, color: 'var(--faint)' }}>
                {src.note}
              </span>
            )}
          </label>
        ))}
      </div>
    </Card>
  );
}

// ─── Limits card ──────────────────────────────────────────────────────────────

function LimitsCard() {
  // MOCK-MOCK: limit from GET /api/v1/applications/auto/settings
  const [limit, setLimit] = useState(30);

  return (
    <Card className="cfg">
      <h2>
        <IconClock />
        Лимиты и анти-бан
      </h2>
      <div className="desc">Чтобы не словить блокировку площадки.</div>
      <label className="input-label">Откликов в сутки</label>
      <div className="limit-row">
        <span className="limit-val">{limit}</span>
        <input
          type="range"
          min={5}
          max={100}
          value={limit}
          onChange={(e) => setLimit(Number(e.target.value))}
          style={{ flex: 1, accentColor: 'var(--accent)', height: 6 }}
        />
      </div>
      <div className="limit-hint">
        <IconWarn />
        hh.ru рекомендует не более 100/день. Безопасный диапазон 30-50.
      </div>
      <div className="set-row" style={{ marginTop: 14 }}>
        <div>
          <div className="lbl">Джиттер-задержка</div>
          <div className="hint">Случайная пауза между откликами (имитация человека)</div>
        </div>
        <span className="badge badge-faint" style={{ marginLeft: 'auto', flexShrink: 0 }}>
          40-90 сек
        </span>
      </div>
    </Card>
  );
}

// ─── Cover tone card ──────────────────────────────────────────────────────────

const TONES = ['Деловой', 'Дружелюбный', 'Краткий'] as const;
type CoverTone = typeof TONES[number];

function CoverToneCard() {
  // MOCK-MOCK: tone from GET /api/v1/applications/auto/settings
  const [tone, setTone] = useState<CoverTone>('Деловой');

  return (
    <Card className="cfg">
      <h2>
        <IconMail />
        Тон сопроводительного
      </h2>
      <div className="desc">AI пишет письмо под каждую вакансию в выбранном тоне.</div>
      <div className="tone-seg">
        {TONES.map((t) => (
          <button key={t} className={tone === t ? 'act' : ''} onClick={() => setTone(t)}>
            {t}
          </button>
        ))}
      </div>
    </Card>
  );
}

// ─── Follow-up card ───────────────────────────────────────────────────────────

const FU_MODES = ['suggest', 'auto'] as const;
type FuMode = typeof FU_MODES[number];

function FollowUpCard() {
  // MOCK-MOCK: followup settings from GET /api/v1/applications/followup-settings
  const [fuEnabled, setFuEnabled] = useState(true);
  const [days, setDays] = useState('5 дней');
  const [maxAttempts, setMaxAttempts] = useState('2');
  const [fuMode, setFuMode] = useState<FuMode>('suggest');

  return (
    <Card className="cfg">
      <h2>
        <IconRepeat />
        Авто follow-up
      </h2>
      <div className="desc">Вежливое напоминание, если работодатель не ответил.</div>
      <div className="set-row">
        <div>
          <div className="lbl">Включить напоминания</div>
        </div>
        <Toggle checked={fuEnabled} onChange={setFuEnabled} ariaLabel="Включить follow-up" />
      </div>
      <div className="set-row">
        <div>
          <div className="lbl">Через сколько дней без ответа</div>
        </div>
        <select
          className="input"
          style={{ width: 'auto', marginLeft: 'auto' }}
          value={days}
          onChange={(e) => setDays(e.target.value)}
        >
          <option>5 дней</option>
          <option>7 дней</option>
          <option>3 дня</option>
        </select>
      </div>
      <div className="set-row">
        <div>
          <div className="lbl">Максимум напоминаний</div>
        </div>
        <select
          className="input"
          style={{ width: 'auto', marginLeft: 'auto' }}
          value={maxAttempts}
          onChange={(e) => setMaxAttempts(e.target.value)}
        >
          <option>2</option>
          <option>1</option>
          <option>3</option>
        </select>
      </div>
      <div className="set-row">
        <div>
          <div className="lbl">Режим</div>
          <div className="hint">suggest - класть черновик; auto - отправлять самому</div>
        </div>
        <div className="tone-seg" style={{ marginLeft: 'auto', flexShrink: 0 }}>
          {FU_MODES.map((m) => (
            <button key={m} className={fuMode === m ? 'act' : ''} onClick={() => setFuMode(m)}>
              {m}
            </button>
          ))}
        </div>
      </div>
    </Card>
  );
}

// ─── Right column: candidates preview ────────────────────────────────────────

function CandidatesCard() {
  return (
    <Card className="preview-card">
      <h3>
        Кандидаты под фильтр{' '}
        {/* MOCK-MOCK: count from GET /api/v1/search/results with autopilot filter */}
        <Badge tone="blue">{MOCK_MOCK_candidates.length}</Badge>
      </h3>
      {/* MOCK-MOCK: candidate list from GET /api/v1/search/results */}
      {MOCK_MOCK_candidates.map((c) => (
        <div key={`${c.initials}-${c.company}`} className="cand">
          <span className="clogo" style={{ background: c.bg }}>
            {c.initials}
          </span>
          <div>
            <div className="cn">{c.title}</div>
            <div className="cc">{c.company}</div>
          </div>
          <span className="cs">
            <Score value={c.score} />
          </span>
        </div>
      ))}
    </Card>
  );
}

// ─── Right column: dispatch log ───────────────────────────────────────────────

function LogStatusIcon({ status }: { status: LogStatus }) {
  if (status === 'ok') {
    return (
      <div className="lic ok">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 14, height: 14 }}>
          <path d="M5 12l5 5L20 7" />
        </svg>
      </div>
    );
  }
  if (status === 'q') {
    return (
      <div className="lic q">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 14, height: 14 }}>
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v5l3 2" />
        </svg>
      </div>
    );
  }
  return (
    <div className="lic er">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" style={{ width: 14, height: 14 }}>
        <path d="M18 6 6 18M6 6l12 12" />
      </svg>
    </div>
  );
}

function LogCard() {
  return (
    <Card className="log-card">
      <div className="log-head">
        <h3>Лог отправок</h3>
        <Badge tone="faint">сегодня</Badge>
      </div>
      <div className="log">
        {/* MOCK-MOCK: log items from GET /api/v1/applications/auto/log */}
        {MOCK_MOCK_log.map((item, i) => (
          <div key={i} className="log-item">
            <LogStatusIcon status={item.status} />
            <div>{item.text}</div>
            <span className="lt">{item.time}</span>
          </div>
        ))}
      </div>
      <div style={{ padding: '0 20px 18px' }}>
        {/* MOCK-MOCK: remaining count from GET /api/v1/applications/auto/status */}
        <div className="limit-banner" data-mock="MOCK-MOCK">
          <IconInfo />
          Осталось 18 откликов до дневного лимита. Дальше автопилот встанет на паузу до завтра.
        </div>
      </div>
    </Card>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function AutopilotPage() {
  // MOCK-MOCK: active state from GET /api/v1/applications/auto/status
  const [active, setActive] = useState(MOCK_MOCK_status.active);

  return (
    <>
      <PageHeader
        crumb="Работа"
        title="Авто-отклики"
        sub={active ? 'автопилот настроен и работает' : 'автопилот на паузе'}
      />

      {/* MOCK-MOCK: banner data from GET /api/v1/applications/auto/status */}
      <ApBanner active={active} onToggle={setActive} />

      <div className="ap-layout">
        {/* LEFT: config */}
        <div>
          <FilterCard />
          <SourcesCard />
          <LimitsCard />
          <CoverToneCard />
          <FollowUpCard />

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button className="btn btn-ghost">Сбросить</button>
            {/* MOCK-MOCK: save wires to PATCH /api/v1/applications/auto/settings */}
            <button className="btn btn-primary">
              <IconCheck />
              Сохранить настройки
            </button>
          </div>
        </div>

        {/* RIGHT: candidates + log */}
        <aside className="right-col">
          <CandidatesCard />
          <LogCard />
        </aside>
      </div>
    </>
  );
}
