import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/PageHeader';
import { Card, Chip, Score, Skeleton } from '@/components/ui';
import { useResumes } from '@/lib/hooks/useResumes';
import { useSources } from '@/lib/hooks/useSources';
import { useSearch } from '@/lib/hooks/useSearch';
import type { SearchItem } from '@/lib/api/search';
import type { Source } from '@/lib/api/sources';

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
  sources: Set<string>;
}

function FilterPanel({
  filters,
  setFilters,
  sources,
  open,
  onSearch,
  onReset,
  isPending,
}: {
  filters: FilterState;
  setFilters: React.Dispatch<React.SetStateAction<FilterState>>;
  sources: Source[];
  open: boolean;
  onSearch: () => void;
  onReset: () => void;
  isPending?: boolean;
}) {
  function toggleChip(chip: string) {
    setFilters((prev) => {
      const next = new Set(prev.activeStack);
      if (next.has(chip)) next.delete(chip);
      else next.add(chip);
      return { ...prev, activeStack: next };
    });
  }

  function toggleSource(name: string) {
    setFilters((prev) => {
      const next = new Set(prev.sources);
      if (next.has(name)) next.delete(name);
      else next.add(name);
      return { ...prev, sources: next };
    });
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
          {sources.length === 0 && (
            <span style={{ fontSize: 12.5, color: 'var(--muted)' }}>Нет доступных источников</span>
          )}
          {sources.map((s) => {
            const canRead = s.capabilities.can_read;
            const checked = canRead && filters.sources.has(s.name);
            return (
              <label
                key={s.name}
                className={`src-opt${checked ? ' on' : ''}`}
                style={!canRead ? { opacity: 0.55, cursor: 'not-allowed' } : undefined}
              >
                <input
                  type="checkbox"
                  checked={checked}
                  disabled={!canRead}
                  onChange={() => toggleSource(s.name)}
                  style={{ position: 'absolute', opacity: 0 }}
                />
                <span className="cbox">
                  {checked && (
                    <svg viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" style={{ width: 10, height: 10 }}>
                      <path d="M5 12l5 5L20 7" />
                    </svg>
                  )}
                </span>
                {s.name}
                {!canRead && <span style={{ fontFamily: "'Geist Mono'", fontSize: 10, color: 'var(--faint)' }}>недоступен</span>}
              </label>
            );
          })}
        </div>
      </div>

      <button
        className="btn btn-primary"
        style={{ justifyContent: 'center' }}
        onClick={onSearch}
        disabled={isPending || filters.sources.size === 0}
      >
        {isPending ? <><span className="btn-spin" />Поиск...</> : <><IconSearch />Найти</>}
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

function formatSalary(from: number | null, to: number | null, currency: string | null): string | null {
  if (!from && !to) return null;
  const cur = currency === 'RUR' || currency === 'RUB' ? '₽' : (currency ?? '');
  const fmt = (n: number) => n.toLocaleString('ru-RU');
  if (from && to) return `${fmt(from)} – ${fmt(to)} ${cur}`.trim();
  if (from) return `от ${fmt(from)} ${cur}`.trim();
  return `до ${fmt(to!)} ${cur}`.trim();
}

function VacancyCard({ item, resumeId }: { item: SearchItem; resumeId: string | null }) {
  const company = item.company ?? item.source;
  const initials = (company || item.title).slice(0, 2).toUpperCase();
  const salary = formatSalary(item.salary_from, item.salary_to, item.currency);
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
        {salary && (
          <div className="vac-salary">{salary}</div>
        )}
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
  sources: new Set(),
};

export function SearchPage() {
  const [filters, setFilters] = useState<FilterState>(DEFAULT_FILTERS);
  const [sort, setSort] = useState<SortOption>('score');
  const [filterOpen, setFilterOpen] = useState(false);
  const [resumeId, setResumeId] = useState<string>('');

  const resumesQ = useResumes();
  const sourcesQ = useSources();
  const search = useSearch();

  const resumes = resumesQ.data ?? [];
  const sources = sourcesQ.data ?? [];

  // Default the resume picker to the user's default/first resume.
  const effectiveResumeId = resumeId || resumes.find((r) => r.is_default)?.id || resumes[0]?.id || '';

  // Once the source catalog loads, default to every readable source checked.
  useEffect(() => {
    if (sources.length === 0 || filters.sources.size > 0) return;
    setFilters((prev) => ({
      ...prev,
      sources: new Set(sources.filter((s) => s.capabilities.can_read).map((s) => s.name)),
    }));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sources]);

  const searchData = search.data;
  const items = useMemo(() => {
    const raw = searchData?.items ?? [];
    if (sort !== 'score') return raw;
    return [...raw].sort((a, b) => b.score - a.score);
  }, [searchData, sort]);

  function handleSearch() {
    if (!effectiveResumeId || filters.sources.size === 0) return;
    setFilterOpen(false);
    search.mutate({
      resume_id: effectiveResumeId,
      sources: [...filters.sources],
      role: filters.role || null,
      stack: [...filters.activeStack],
      salary_from: filters.salaryFrom ? Number(filters.salaryFrom) : null,
      location: filters.location || null,
      is_remote: filters.remoteOnly,
      limit: 20,
    });
  }

  function handleReset() {
    setFilters({ ...DEFAULT_FILTERS, activeStack: new Set(DEFAULT_STACK_ON), sources: filters.sources });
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
          sources={sources}
          open={filterOpen}
          onSearch={handleSearch}
          onReset={handleReset}
          isPending={search.isPending}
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
              disabled={search.isPending || !effectiveResumeId || filters.sources.size === 0}
            >
              {search.isPending ? <><span className="btn-spin" />Поиск...</> : <><IconSearch />Найти</>}
            </button>
          </div>

          {resumes.length === 0 && (
            <Card style={{ padding: 28, textAlign: 'center', color: 'var(--muted)' }}>
              Добавьте резюме на странице <Link className="link" to="/resumes">Резюме</Link>, чтобы искать вакансии под него.
            </Card>
          )}

          {errorMessage && (
            <Card style={{ padding: 20, borderColor: 'var(--danger)', color: 'var(--danger)' }}>
              {errorMessage}
            </Card>
          )}

          {!!searchData?.failed_sources.length && (
            <Card style={{ padding: '12px 16px', borderColor: 'var(--warn, #b58a00)', color: 'var(--warn, #b58a00)', fontSize: 13 }}>
              Не удалось получить вакансии с: {searchData.failed_sources.join(', ')} — источник может быть временно
              недоступен (антибот/лимиты). Остальные результаты ниже.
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
