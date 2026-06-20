import { useState } from 'react';
import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/PageHeader';
import { Card, Chip, Score, Skeleton } from '@/components/ui';

// ─── SearchPage - 1:1 with design/app/search.html (TZ §22) ───────────────────
// All data is MOCK-MOCK (TZ §23). Endpoints listed per block.

// ─── Types ────────────────────────────────────────────────────────────────────

type SortOption = 'score' | 'date' | 'salary';

interface VacancyResult {
  id: string;
  initials: string;
  bg: string;
  title: string;
  company: string;
  location: string;
  salaryLabel: string;
  stack: string[];
  source: string;
  postedLabel: string;
  matchScore: number;
}

// ─── MOCK-MOCK: search results - replace with POST /api/v1/search + GET /api/v1/search/results ─
const MOCK_MOCK_results: VacancyResult[] = [
  {
    id: '1',
    initials: 'YD',
    bg: '#5b3df5',
    title: 'Senior Python Developer',
    company: 'Яндекс',
    location: 'Москва - можно удалённо',
    salaryLabel: 'от 350 000 руб.',
    stack: ['Python', 'FastAPI', 'PostgreSQL', 'Kafka'],
    source: 'hh.ru',
    postedLabel: '2 часа назад',
    matchScore: 94,
  },
  {
    id: '2',
    initials: 'AV',
    bg: '#0a7c3f',
    title: 'Backend Engineer (Python/Go)',
    company: 'Avito',
    location: 'удалённо',
    salaryLabel: '300 000 - 420 000 руб.',
    stack: ['Python', 'Go', 'Docker', 'k8s'],
    source: 'SuperJob',
    postedLabel: 'вчера',
    matchScore: 88,
  },
  {
    id: '3',
    initials: 'OZ',
    bg: '#d6001c',
    title: 'Python Developer (Middle+)',
    company: 'Ozon Tech',
    location: 'Москва',
    salaryLabel: 'от 250 000 руб.',
    stack: ['Python', 'Django', 'PostgreSQL'],
    source: 'hh.ru',
    postedLabel: '3 дня назад',
    matchScore: 71,
  },
];

// ─── MOCK-MOCK: filter defaults - replace with user profile / saved search ────
const STACK_OPTIONS = ['Python', 'FastAPI', 'PostgreSQL', 'Go', 'Docker', 'Celery', 'Redis'];
const DEFAULT_STACK_ON = new Set(['Python', 'FastAPI', 'PostgreSQL']);

// ─── SVG icons ────────────────────────────────────────────────────────────────

function IconSearch() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <circle cx="11" cy="11" r="7" />
      <path d="M16 16l5 5" />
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

function IconSquare() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
      <rect x="3" y="3" width="18" height="18" rx="3" />
    </svg>
  );
}

function IconTimeClock() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </svg>
  );
}

function IconChevLeft() {
  return (
    <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M15 6l-6 6 6 6" />
    </svg>
  );
}

function IconChevRight() {
  return (
    <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M9 6l6 6-6 6" />
    </svg>
  );
}

// ─── Filter panel ─────────────────────────────────────────────────────────────

interface FilterState {
  role: string;
  salaryFrom: string;
  location: string;
  remoteOnly: boolean;
  activeStack: Set<string>;
  sources: { hh: boolean; superjob: boolean };
}

function FilterPanel({
  filters,
  setFilters,
  open,
  onSearch,
  onReset,
}: {
  filters: FilterState;
  setFilters: React.Dispatch<React.SetStateAction<FilterState>>;
  open: boolean;
  onSearch: () => void;
  onReset: () => void;
}) {
  function toggleChip(chip: string) {
    setFilters((prev) => {
      const next = new Set(prev.activeStack);
      if (next.has(chip)) next.delete(chip);
      else next.add(chip);
      return { ...prev, activeStack: next };
    });
  }

  function toggleSource(key: 'hh' | 'superjob') {
    setFilters((prev) => ({
      ...prev,
      sources: { ...prev.sources, [key]: !prev.sources[key] },
    }));
  }

  return (
    <Card className={`filters${open ? ' open' : ''}`} id="filters">
      <h3>
        Фильтры
        <span
          className="reset"
          onClick={onReset}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => e.key === 'Enter' && onReset()}
        >
          Сбросить
        </span>
      </h3>

      <div className="fgroup">
        <label>Роль</label>
        <input
          className="input"
          value={filters.role}
          placeholder="напр. Python разработчик"
          onChange={(e) => setFilters((p) => ({ ...p, role: e.target.value }))}
        />
      </div>

      <div className="fgroup">
        <label>Стек</label>
        <div className="stack-chips">
          {STACK_OPTIONS.map((chip) => (
            <span
              key={chip}
              className={`schip${filters.activeStack.has(chip) ? ' on' : ''}`}
              onClick={() => toggleChip(chip)}
              role="checkbox"
              aria-checked={filters.activeStack.has(chip)}
              tabIndex={0}
              onKeyDown={(e) => e.key === 'Enter' && toggleChip(chip)}
            >
              {chip}
            </span>
          ))}
        </div>
      </div>

      <div className="fgroup">
        <label>Зарплата, руб.</label>
        <div className="sal-row">
          <input
            className="input"
            placeholder="от"
            value={filters.salaryFrom}
            onChange={(e) => setFilters((p) => ({ ...p, salaryFrom: e.target.value }))}
          />
          <span>-</span>
          <input className="input" placeholder="до" />
        </div>
      </div>

      <div className="fgroup">
        <label>Локация</label>
        <input
          className="input"
          placeholder="Москва, удалёнка..."
          value={filters.location}
          onChange={(e) => setFilters((p) => ({ ...p, location: e.target.value }))}
        />
      </div>

      <div className="toggle-wrap">
        <span className="toggle-label">Только удалёнка</span>
        <label className="toggle" style={{ marginLeft: 'auto' }}>
          <input
            type="checkbox"
            checked={filters.remoteOnly}
            onChange={(e) => setFilters((p) => ({ ...p, remoteOnly: e.target.checked }))}
          />
          <span className="toggle-track" />
        </label>
      </div>

      <div className="fgroup">
        <label>Источники</label>
        <div className="src-list">
          <label className="src-opt">
            <input
              type="checkbox"
              checked={filters.sources.hh}
              onChange={() => toggleSource('hh')}
              style={{ position: 'absolute', opacity: 0 }}
            />
            <span className="cbox">
              {filters.sources.hh && (
                <svg viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" style={{ width: 10, height: 10 }}>
                  <path d="M5 12l5 5L20 7" />
                </svg>
              )}
            </span>
            hh.ru
          </label>
          <label className="src-opt">
            <input
              type="checkbox"
              checked={filters.sources.superjob}
              onChange={() => toggleSource('superjob')}
              style={{ position: 'absolute', opacity: 0 }}
            />
            <span className="cbox">
              {filters.sources.superjob && (
                <svg viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" style={{ width: 10, height: 10 }}>
                  <path d="M5 12l5 5L20 7" />
                </svg>
              )}
            </span>
            SuperJob
          </label>
        </div>
      </div>

      <button className="btn btn-primary" style={{ justifyContent: 'center' }} onClick={onSearch}>
        <IconSearch />
        Найти
      </button>
    </Card>
  );
}

// ─── Vacancy card (result item) ───────────────────────────────────────────────

function VacancyCard({ vac }: { vac: VacancyResult }) {
  return (
    <div className="card vac">
      <span className="vac-logo" style={{ background: vac.bg }}>
        {vac.initials}
      </span>
      <div className="vac-main">
        <div className="vac-top">
          <div>
            <div className="vac-title">{vac.title}</div>
            <div className="vac-co">{vac.company} - {vac.location}</div>
          </div>
          <div className="vac-sal">{vac.salaryLabel}</div>
        </div>
        <div className="vac-tags">
          {vac.stack.map((tag) => (
            <Chip key={tag}>{tag}</Chip>
          ))}
        </div>
        <div className="vac-foot">
          <span className="meta">
            <IconSquare />
            {vac.source}
          </span>
          <span className="meta">
            <IconTimeClock />
            {vac.postedLabel}
          </span>
          <Score value={vac.matchScore} />
          <span className="sp" style={{ flex: 1 }} />
          <Link className="btn btn-ghost btn-sm" to={`/vacancy/${vac.id}`}>
            Открыть
          </Link>
          <Link className="btn btn-primary btn-sm" to={`/vacancy/${vac.id}`}>
            <IconBolt />
            Откликнуться
          </Link>
        </div>
      </div>
    </div>
  );
}

// ─── Loading skeleton row ─────────────────────────────────────────────────────

function VacancySkeleton() {
  return (
    <div className="card vac" aria-hidden="true">
      <Skeleton width={46} height={46} style={{ borderRadius: 12, flexShrink: 0 }} />
      <div className="vac-main" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        <Skeleton height={16} width="55%" />
        <Skeleton height={12} width="35%" />
        <div style={{ display: 'flex', gap: 6, marginTop: 4 }}>
          <Skeleton height={24} width={60} style={{ borderRadius: 7 }} />
          <Skeleton height={24} width={60} style={{ borderRadius: 7 }} />
          <Skeleton height={24} width={60} style={{ borderRadius: 7 }} />
        </div>
      </div>
    </div>
  );
}

// ─── Pagination ───────────────────────────────────────────────────────────────

function Pager({
  current,
  total,
  onChange,
}: {
  current: number;
  total: number;
  onChange: (page: number) => void;
}) {
  const pages = Array.from({ length: total }, (_, i) => i + 1);
  return (
    <div className="pager">
      <button onClick={() => onChange(Math.max(1, current - 1))}>
        <IconChevLeft />
      </button>
      {pages.map((p) => (
        <button key={p} className={p === current ? 'on' : ''} onClick={() => onChange(p)}>
          {p}
        </button>
      ))}
      <button onClick={() => onChange(Math.min(total, current + 1))}>
        <IconChevRight />
      </button>
    </div>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

const DEFAULT_FILTERS: FilterState = {
  role: 'Backend Engineer',
  salaryFrom: '200000',
  location: 'Москва',
  remoteOnly: true,
  activeStack: new Set(DEFAULT_STACK_ON),
  sources: { hh: true, superjob: true },
};

export function SearchPage() {
  const [filters, setFilters] = useState<FilterState>(DEFAULT_FILTERS);
  const [sort, setSort] = useState<SortOption>('score');
  const [page, setPage] = useState(1);
  const [filterOpen, setFilterOpen] = useState(false);
  // MOCK-MOCK: loading state wires to POST /api/v1/search mutation
  const [loading, setLoading] = useState(false);

  function handleSearch() {
    // MOCK-MOCK: replace with useMutation POST /api/v1/search
    setLoading(true);
    setTimeout(() => setLoading(false), 800);
    setFilterOpen(false);
  }

  function handleReset() {
    setFilters({
      ...DEFAULT_FILTERS,
      activeStack: new Set(DEFAULT_STACK_ON),
    });
  }

  return (
    <>
      <PageHeader
        crumb="Вакансии"
        title="Поиск вакансий"
        // MOCK-MOCK: source count from GET /api/v1/sources (connected count)
        sub="по 2 подключённым источникам"
        actions={
          <button
            className="btn btn-secondary filter-fab"
            onClick={() => setFilterOpen((p) => !p)}
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" style={{ width: 15, height: 15 }}>
              <path d="M4 6h16M7 12h10M10 18h4" />
            </svg>
            Фильтры
          </button>
        }
      />

      <div className="search-layout">
        {/* FILTERS */}
        <FilterPanel
          filters={filters}
          setFilters={setFilters}
          open={filterOpen}
          onSearch={handleSearch}
          onReset={handleReset}
        />

        {/* RESULTS */}
        <section>
          <div className="res-head">
            {/* MOCK-MOCK: total count from GET /api/v1/search/results */}
            <div className="cnt">
              Найдено <b>{MOCK_MOCK_results.length}</b> вакансий - дубли убраны
            </div>
            <div className="sortbar">
              Сортировка{' '}
              <select
                className="input"
                value={sort}
                onChange={(e) => setSort(e.target.value as SortOption)}
              >
                <option value="score">по матч-скору</option>
                <option value="date">по дате</option>
                <option value="salary">по зарплате</option>
              </select>
            </div>
          </div>

          <div className="vac-list">
            {loading ? (
              <>
                <VacancySkeleton />
                <VacancySkeleton />
                <VacancySkeleton />
              </>
            ) : (
              MOCK_MOCK_results.map((vac) => <VacancyCard key={vac.id} vac={vac} />)
            )}
          </div>

          {/* MOCK-MOCK: pagination from GET /api/v1/search/results (meta.total_pages) */}
          <Pager current={page} total={4} onChange={setPage} />
        </section>
      </div>
    </>
  );
}
