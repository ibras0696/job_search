import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/PageHeader';
import { Card, Chip, Score, Skeleton } from '@/components/ui';
import { useResumes } from '@/lib/hooks/useResumes';
import { useSources } from '@/lib/hooks/useSources';
import { useSearch } from '@/lib/hooks/useSearch';
import type { SearchItem } from '@/lib/api/search';

// ─── SearchPage - wired to POST /search (AI-scored) ──────────────────────────
// Resume picker (GET /resumes) + source picker (GET /sources) + filters ->
// POST /search. Results carry their scored SearchItem to /vacancy via router state.

// ─── Types ────────────────────────────────────────────────────────────────────

type SortOption = 'score' | 'date';

// Stack chips offered in the filter panel (UI affordance, sent to POST /search).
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

// ─── Vacancy card (real scored result from POST /search) ─────────────────────

function colorFor(seed: string): string {
  const palette = ['#5b3df5', '#0a7c3f', '#d6001c', '#b6553a', '#1f6feb', '#7d5621'];
  let h = 0;
  for (let i = 0; i < seed.length; i++) h = (h * 31 + seed.charCodeAt(i)) >>> 0;
  return palette[h % palette.length];
}

function VacancyCard({ item, resumeId }: { item: SearchItem; resumeId: string | null }) {
  const company = item.company ?? item.source;
  const initials = (company || item.title).slice(0, 2).toUpperCase();
  // The vacancy detail has no standalone endpoint, so carry the scored item
  // through router state for /vacancy to render + apply against.
  const to = { pathname: `/vacancy/${encodeURIComponent(item.external_id)}`, search: '' };
  const navState = { vacancy: item, resumeId };
  return (
    <div className="card vac">
      <span className="vac-logo" style={{ background: colorFor(company) }}>
        {initials}
      </span>
      <div className="vac-main">
        <div className="vac-top">
          <div>
            <div className="vac-title">{item.title}</div>
            <div className="vac-co">{company}</div>
          </div>
          <Score value={item.score} />
        </div>
        {item.reasons.length > 0 && (
          <div className="vac-tags">
            {item.reasons.slice(0, 4).map((reason, i) => (
              <Chip key={i}>{reason}</Chip>
            ))}
          </div>
        )}
        <div className="vac-foot">
          <span className="meta">
            <IconSquare />
            {item.source}
          </span>
          <span className="sp" style={{ flex: 1 }} />
          {item.url && (
            <a className="btn btn-ghost btn-sm" href={item.url} target="_blank" rel="noreferrer">
              На сайте
            </a>
          )}
          <Link className="btn btn-primary btn-sm" to={to} state={navState}>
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
  const [filterOpen, setFilterOpen] = useState(false);
  const [resumeId, setResumeId] = useState<string>('');
  const [source, setSource] = useState<string>('');

  const resumesQ = useResumes();
  const sourcesQ = useSources();
  const search = useSearch();

  const resumes = resumesQ.data ?? [];
  const sources = sourcesQ.data ?? [];

  // Default the pickers to the user's first resume + first available source.
  const effectiveResumeId = resumeId || resumes.find((r) => r.is_default)?.id || resumes[0]?.id || '';
  const effectiveSource = source || sources[0]?.name || '';

  const searchData = search.data;
  const items = useMemo(() => {
    const raw = searchData?.items ?? [];
    if (sort !== 'score') return raw;
    return [...raw].sort((a, b) => b.score - a.score);
  }, [searchData, sort]);

  function handleSearch() {
    if (!effectiveResumeId || !effectiveSource) return;
    setFilterOpen(false);
    search.mutate({
      resume_id: effectiveResumeId,
      source: effectiveSource,
      role: filters.role || null,
      stack: [...filters.activeStack],
      salary_from: filters.salaryFrom ? Number(filters.salaryFrom) : null,
      location: filters.location || null,
      is_remote: filters.remoteOnly,
      limit: 20,
    });
  }

  function handleReset() {
    setFilters({ ...DEFAULT_FILTERS, activeStack: new Set(DEFAULT_STACK_ON) });
  }

  const errorMessage =
    search.error instanceof Error ? search.error.message : search.error ? 'Не удалось выполнить поиск' : null;

  return (
    <>
      <PageHeader
        crumb="Вакансии"
        title="Поиск вакансий"
        sub={sources.length ? `${sources.length} доступных источников` : 'Подключите источник в разделе Источники'}
        actions={
          <button className="btn btn-secondary filter-fab" onClick={() => setFilterOpen((p) => !p)}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" style={{ width: 15, height: 15 }}>
              <path d="M4 6h16M7 12h10M10 18h4" />
            </svg>
            Фильтры
          </button>
        }
      />

      <div className="search-layout">
        <FilterPanel
          filters={filters}
          setFilters={setFilters}
          open={filterOpen}
          onSearch={handleSearch}
          onReset={handleReset}
        />

        <section>
          <div className="res-head" style={{ flexWrap: 'wrap', gap: 12 }}>
            <div className="sortbar">
              Резюме{' '}
              <select className="input" value={effectiveResumeId} onChange={(e) => setResumeId(e.target.value)}>
                {resumes.length === 0 && <option value="">нет резюме</option>}
                {resumes.map((r) => (
                  <option key={r.id} value={r.id}>{r.title}</option>
                ))}
              </select>
            </div>
            <div className="sortbar">
              Источник{' '}
              <select className="input" value={effectiveSource} onChange={(e) => setSource(e.target.value)}>
                {sources.length === 0 && <option value="">нет источников</option>}
                {sources.map((s) => (
                  <option key={s.name} value={s.name}>{s.name}</option>
                ))}
              </select>
            </div>
            <div className="sortbar">
              Сортировка{' '}
              <select className="input" value={sort} onChange={(e) => setSort(e.target.value as SortOption)}>
                <option value="score">по матч-скору</option>
                <option value="date">по источнику</option>
              </select>
            </div>
            <span className="sp" style={{ flex: 1 }} />
            <button
              className="btn btn-primary btn-sm"
              onClick={handleSearch}
              disabled={search.isPending || !effectiveResumeId || !effectiveSource}
            >
              {search.isPending ? 'Поиск...' : 'Найти'}
            </button>
          </div>

          {resumes.length === 0 && (
            <Card style={{ padding: 28, textAlign: 'center', color: 'var(--muted)' }}>
              Добавьте резюме на странице <Link className="link" to="/resumes">Резюме</Link>, чтобы искать вакансии под него.
            </Card>
          )}

          {errorMessage && (
            <Card style={{ padding: 20, borderColor: 'var(--danger)', color: 'var(--danger)' }}>
              {errorMessage}. Проверьте, что подключён источник и AI-ключ в разделе Источники.
            </Card>
          )}

          <div className="vac-list">
            {search.isPending ? (
              <>
                <VacancySkeleton />
                <VacancySkeleton />
                <VacancySkeleton />
              </>
            ) : search.isSuccess && items.length === 0 ? (
              <Card style={{ padding: 24, textAlign: 'center', color: 'var(--muted)' }}>
                Ничего не найдено. Поменяйте фильтры или источник.
              </Card>
            ) : (
              items.map((item) => (
                <VacancyCard key={`${item.source}:${item.external_id}`} item={item} resumeId={effectiveResumeId} />
              ))
            )}
          </div>
        </section>
      </div>
    </>
  );
}
