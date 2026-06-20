import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Card, Chip } from '@/components/ui';

// ─── VacancyPage - 1:1 with design/app/vacancy.html (TZ §22) ─────────────────
// All data is MOCK-MOCK (TZ §23). Endpoints listed per block.

// ─── Types ────────────────────────────────────────────────────────────────────

interface MatchCriterion {
  label: string;
  value: number;
  warn?: boolean;
}

interface AiPlus {
  text: string;
}

interface AiMinus {
  text: string;
}

interface RedFlag {
  text: string;
}

interface VacancyDetail {
  id: string;
  initials: string;
  bg: string;
  title: string;
  company: string;
  industry: string;
  location: string;
  isRemote: boolean;
  salary: string;
  source: string;
  sourceUrl: string;
  postedLabel: string;
  matchScore: number;
  matchCriteria: MatchCriterion[];
  aiSummary: string;
  aiPlus: AiPlus[];
  aiMinus: AiMinus[];
  redFlags: RedFlag[];
  descriptionHtml: React.ReactNode;
  stack: string[];
}

// ─── MOCK-MOCK: vacancy detail - replace with GET /api/v1/vacancies/{id} ──────
const MOCK_MOCK_vacancy: VacancyDetail = {
  id: '1',
  initials: 'YD',
  bg: '#5b3df5',
  title: 'Senior Python Developer',
  company: 'Яндекс',
  industry: 'IT-инфраструктура',
  location: 'Москва',
  isRemote: true,
  salary: 'от 350 000 руб.',
  source: 'hh.ru',
  sourceUrl: 'https://hh.ru',
  postedLabel: '2 часа назад',
  matchScore: 94,
  matchCriteria: [
    { label: 'Технический стек', value: 96 },
    { label: 'Опыт и грейд', value: 90 },
    { label: 'Условия и гео', value: 98 },
    { label: 'Доп. требования', value: 74, warn: true },
  ],
  aiSummary:
    'Вакансия сильно совпадает с вашим профилем по бэкенд-стеку. Зарплатная вилка выше вашего текущего уровня, а требования к опыту вы перекрываете.',
  aiPlus: [
    { text: 'Python + FastAPI - ваш основной стек 4 года' },
    { text: 'Опыт с PostgreSQL и async совпадает 1:1' },
    { text: 'Удалёнка доступна, как вы и искали' },
  ],
  aiMinus: [
    { text: 'Требуется Kafka - у вас только в pet-проектах' },
    { text: 'Грейд Senior, нужны примеры лидерства' },
  ],
  redFlags: [
    { text: 'Red flag: «работа в режиме многозадачности» и «стрессоустойчивость» в требованиях.' },
  ],
  stack: ['Python', 'FastAPI', 'PostgreSQL', 'Kafka', 'Docker'],
  descriptionHtml: null,
};

// ─── SVG icons ────────────────────────────────────────────────────────────────

function IconPin() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" style={{ width: 16, height: 16 }}>
      <path d="M12 2C8 2 5 5 5 9c0 5 7 13 7 13s7-8 7-13c0-4-3-7-7-7Z" />
      <circle cx="12" cy="9" r="2.5" />
    </svg>
  );
}

function IconRuble() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" style={{ width: 16, height: 16 }}>
      <path d="M12 1v22M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
    </svg>
  );
}

function IconSquare() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" style={{ width: 16, height: 16 }}>
      <rect x="3" y="3" width="18" height="18" rx="3" />
    </svg>
  );
}

function IconClock() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" style={{ width: 16, height: 16 }}>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </svg>
  );
}

function IconDoc() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" style={{ width: 18, height: 18 }}>
      <path d="M4 4h16v16H4z" />
      <path d="M8 9h8M8 13h8M8 17h5" />
    </svg>
  );
}

function IconBolt() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M13 3L4 14h7l-1 7 10-12h-7l0-6Z" />
    </svg>
  );
}

function IconUser() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <circle cx="12" cy="8" r="4" />
      <path d="M4 21c0-4 4-6 8-6s8 2 8 6" />
    </svg>
  );
}

function IconLink() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1" />
    </svg>
  );
}

function IconChevLeft() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 14, height: 14 }}>
      <path d="M15 6l-6 6 6 6" />
    </svg>
  );
}

function IconCheckOk() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 15, height: 15 }}>
      <path d="M5 12l5 5L20 7" />
    </svg>
  );
}

function IconWarnTri() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 15, height: 15 }}>
      <path d="M12 9v4M12 17h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" />
    </svg>
  );
}

function IconFlag() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 16, height: 16 }}>
      <path d="M4 21V4M4 4h13l-2 4 2 4H4" />
    </svg>
  );
}

// ─── Vacancy header card ──────────────────────────────────────────────────────

function VacancyHeader({ vac }: { vac: VacancyDetail }) {
  return (
    <div className="card vhead">
      <span className="vhead-logo" style={{ background: vac.bg }}>{vac.initials}</span>
      <div style={{ flex: 1 }}>
        <h1>{vac.title}</h1>
        <div className="co">{vac.company} - {vac.industry}</div>
        <div className="vmeta">
          <span className="m">
            <IconPin />
            {vac.location} - {vac.isRemote ? <b>можно удалённо</b> : <span>офис</span>}
          </span>
          <span className="m">
            <IconRuble />
            <b>{vac.salary}</b>
          </span>
          <span className="m">
            <IconSquare />
            источник <b>{vac.source}</b>
          </span>
          <span className="m">
            <IconClock />
            {vac.postedLabel}
          </span>
        </div>
        <div className="vac-tags" style={{ marginTop: 16 }}>
          {vac.stack.map((tag) => (
            <Chip key={tag}>{tag}</Chip>
          ))}
        </div>
      </div>
    </div>
  );
}

// ─── AI analysis block ────────────────────────────────────────────────────────

function AiAnalysisBlock({ vac }: { vac: VacancyDetail }) {
  return (
    <div className="ai-block">
      <span className="ai-tag">
        <span className="sp">
          <IconBolt />
        </span>
        AI-разбор вакансии
      </span>
      {/* MOCK-MOCK: AI analysis from POST /api/v1/ai/vacancy/analyze */}
      <p className="prose" style={{ marginBottom: 4 }} data-mock="MOCK-MOCK">
        {vac.aiSummary}
      </p>
      <div className="ai-cols">
        <div className="ai-col good">
          <h4>
            <IconCheckOk />
            Что в плюс
          </h4>
          <ul>
            {/* MOCK-MOCK: pros from POST /api/v1/ai/vacancy/analyze */}
            {vac.aiPlus.map((p, i) => (
              <li key={i}>{p.text}</li>
            ))}
          </ul>
        </div>
        <div className="ai-col bad">
          <h4>
            <IconWarnTri />
            На что обратить внимание
          </h4>
          <ul>
            {/* MOCK-MOCK: cons from POST /api/v1/ai/vacancy/analyze */}
            {vac.aiMinus.map((m, i) => (
              <li key={i}>{m.text}</li>
            ))}
          </ul>
        </div>
      </div>
      {/* MOCK-MOCK: red flags from POST /api/v1/ai/vacancy/analyze */}
      {vac.redFlags.length > 0 && (
        <div className="flags">
          {vac.redFlags.map((f, i) => (
            <div key={i} className="flag">
              <IconFlag />
              {f.text}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ─── Description block ────────────────────────────────────────────────────────

// MOCK-MOCK: hardcoded description paragraphs - replace with GET /api/v1/vacancies/{id} raw.description
const MOCK_MOCK_descriptionLines = {
  intro: 'Мы развиваем платформу внутренней инфраструктуры. Ищем сильного бэкенд-инженера, который возьмёт на себя проектирование высоконагруженных сервисов.',
  responsibilities: [
    'Проектировать и развивать микросервисы на Python (FastAPI, asyncio).',
    'Работать с PostgreSQL, оптимизировать запросы под нагрузку.',
    'Строить event-driven обмен на Kafka.',
    'Участвовать в код-ревью и менторить джунов.',
  ],
  requirements: [
    'Опыт коммерческой разработки на Python от 4 лет.',
    'Глубокое понимание async и реляционных БД.',
    'Опыт с Docker и CI/CD.',
  ],
};

function DescriptionBlock() {
  return (
    <div className="card sec-block">
      <h2>
        <IconDoc />
        Описание
      </h2>
      <div className="prose" data-mock="MOCK-MOCK">
        <p>{MOCK_MOCK_descriptionLines.intro}</p>
        <p><b>Чем предстоит заниматься:</b></p>
        <ul>
          {MOCK_MOCK_descriptionLines.responsibilities.map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ul>
        <p><b>Требования:</b></p>
        <ul>
          {MOCK_MOCK_descriptionLines.requirements.map((r) => (
            <li key={r}>{r}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}

// ─── Right sidebar: match score + actions ─────────────────────────────────────

function MatchSidebar({ vac }: { vac: VacancyDetail }) {
  const [applying, setApplying] = useState(false);

  // MOCK-MOCK: apply action wires to POST /api/v1/ai/cover-letter then POST /api/v1/applications
  function handleApply() {
    setApplying(true);
    setTimeout(() => setApplying(false), 1000);
  }

  // Ring geometry: r=54, circumference=339.3
  const circ = 339.3;
  const offset = circ - (circ * vac.matchScore) / 100;

  return (
    <Card className="match-card">
      <div className="match-ring">
        <svg width="128" height="128" viewBox="0 0 128 128">
          <circle cx="64" cy="64" r="54" fill="none" stroke="var(--surface2)" strokeWidth="12" />
          <circle
            cx="64"
            cy="64"
            r="54"
            fill="none"
            stroke="var(--ok)"
            strokeWidth="12"
            strokeLinecap="round"
            strokeDasharray={circ}
            strokeDashoffset={offset}
            transform="rotate(-90 64 64)"
          />
          <text
            x="64"
            y="60"
            textAnchor="middle"
            fontFamily="Geist"
            fontSize="32"
            fontWeight="600"
            fill="var(--ink)"
          >
            {/* MOCK-MOCK: score from POST /api/v1/ai/match */}
            {vac.matchScore}
          </text>
          <text
            x="64"
            y="80"
            textAnchor="middle"
            fontFamily="Geist Mono"
            fontSize="11"
            fill="var(--muted)"
          >
            из 100
          </text>
        </svg>
        <span className="lbl">Матч с вашим резюме</span>
      </div>

      {/* MOCK-MOCK: criteria breakdown from POST /api/v1/ai/match */}
      <div className="crit">
        {vac.matchCriteria.map((c) => (
          <div key={c.label} className="row">
            <div className="rt">
              <span>{c.label}</span>
              <span className="v">{c.value}%</span>
            </div>
            <div className="progress">
              <div
                className="progress-fill"
                style={{
                  width: `${c.value}%`,
                  background: c.warn ? 'var(--warn)' : undefined,
                }}
              />
            </div>
          </div>
        ))}
      </div>

      <div className="match-actions">
        {/* MOCK-MOCK: apply wires to POST /api/v1/ai/cover-letter + POST /api/v1/applications */}
        <button
          className="btn btn-primary btn-lg"
          style={{ justifyContent: 'center' }}
          onClick={handleApply}
          disabled={applying}
        >
          <IconBolt />
          {applying ? 'Генерируем письмо...' : 'Откликнуться с AI-письмом'}
        </button>
        {/* MOCK-MOCK: interview prep link wires to POST /api/v1/interview/sessions */}
        <Link className="btn btn-secondary" style={{ justifyContent: 'center' }} to="/interview">
          <IconUser />
          Подготовиться к интервью
        </Link>
        <a
          className="btn btn-ghost btn-sm"
          style={{ justifyContent: 'center' }}
          href={vac.sourceUrl}
          target="_blank"
          rel="noopener noreferrer"
        >
          <IconLink />
          Открыть на {vac.source}
        </a>
      </div>
    </Card>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function VacancyPage() {
  const { id } = useParams<{ id?: string }>();

  // MOCK-MOCK: vacancy data from GET /api/v1/vacancies/{id}
  // Using static fixture until backend endpoint is ready.
  const vac = { ...MOCK_MOCK_vacancy, id: id ?? MOCK_MOCK_vacancy.id };

  return (
    <div>
      {/* Back navigation */}
      <div className="top" style={{ marginBottom: 0 }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 14 }}>
          <div>
            <Link className="back" to="/search">
              <IconChevLeft />
              К результатам поиска
            </Link>
            {/* Visually hidden h1 for a11y */}
            <h1 style={{ fontSize: 0, margin: 0, height: 0 }}>Вакансия</h1>
          </div>
        </div>
      </div>

      <div className="vac-layout">
        {/* LEFT: details */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          {/* MOCK-MOCK: vacancy header from GET /api/v1/vacancies/{id} */}
          <VacancyHeader vac={vac} />
          {/* MOCK-MOCK: AI block from POST /api/v1/ai/vacancy/analyze */}
          <AiAnalysisBlock vac={vac} />
          <DescriptionBlock />
        </div>

        {/* RIGHT: match + actions */}
        <MatchSidebar vac={vac} />
      </div>
    </div>
  );
}
