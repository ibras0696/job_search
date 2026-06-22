import { useState } from 'react';
import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Card, Score, Toggle } from '@/components/ui';
import { useResumes } from '@/lib/hooks/useResumes';
import { useSources } from '@/lib/hooks/useSources';
import { useSearch } from '@/lib/hooks/useSearch';
import { useApplications } from '@/lib/hooks/useApplication';
import { useDashboardFunnel } from '@/lib/hooks/useDashboard';
import { useLocalStorageState } from '@/lib/hooks/useLocalStorageState';
import type { SearchItem } from '@/lib/api/search';

// AutopilotPage - configures auto-apply and shows REAL data:
//   sources    : GET /sources (can_apply gating)
//   candidates : POST /search against the default resume + current filter
//   log        : GET /applications (recent dispatches)
//   counters   : GET /applications/funnel
// Preferences persist client-side (no backend settings store yet). The actual
// send-engine runs server-side and is still being wired, so the UI is honest
// about that rather than faking "sent today / next batch" numbers.

const STACK_OPTIONS = ['Python', 'FastAPI', 'PostgreSQL', 'Go', 'Docker', 'Celery', 'React', 'TypeScript'];
const TONES = ['Деловой', 'Дружелюбный', 'Краткий'] as const;
type CoverTone = typeof TONES[number];
const FU_MODES = ['suggest', 'auto'] as const;
type FuMode = typeof FU_MODES[number];

interface Settings {
  role: string;
  salaryFrom: string;
  stack: string[];
  remoteOnly: boolean;
  dailyLimit: number;
  tone: CoverTone;
  sources: Record<string, boolean>;
  followup: { enabled: boolean; days: string; maxAttempts: string; mode: FuMode };
}

const DEFAULTS: Settings = {
  role: '',
  salaryFrom: '',
  stack: ['Python', 'FastAPI', 'PostgreSQL'],
  remoteOnly: true,
  dailyLimit: 30,
  tone: 'Деловой',
  sources: {},
  followup: { enabled: true, days: '5 дней', maxAttempts: '2', mode: 'suggest' },
};

// ─── Icons ────────────────────────────────────────────────────────────────────
const svg = (d: string) => (
  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 17, height: 17 }}><path d={d} /></svg>
);
const ICON = {
  filter: svg('M4 6h16M7 12h10M10 18h4'),
  globe: svg('M21 12.2A9 9 0 1 0 12 21'),
  clock: svg('M12 7v5l3 2'),
  mail: svg('M4 6h16v12H4zM4 7l8 6 8-6'),
  repeat: svg('M3 12a9 9 0 1 0 3-6.7L3 8M3 3v5h5'),
  warn: svg('M12 9v4M12 17h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z'),
  check: svg('M5 12l5 5L20 7'),
  bolt: svg('M13 3L4 14h7l-1 7 10-12h-7l0-6Z'),
  search: svg('M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14ZM21 21l-5-5'),
};

function parseVacancy(ref: string): { title: string; source: string } {
  if (/^https?:\/\//i.test(ref)) {
    try {
      const u = new URL(ref);
      return { title: decodeURIComponent(u.pathname.slice(1)) || u.hostname, source: u.hostname.replace('www.', '') };
    } catch { /* fall through */ }
  }
  const parts = ref.split(':');
  if (parts.length >= 3) return { title: parts.slice(2).join(':').trim(), source: parts[0] };
  return { title: ref.length > 48 ? ref.slice(0, 48) + '...' : ref, source: '' };
}

const STAGE_LABEL: Record<string, string> = {
  draft: 'Черновик', sent: 'Отправлен', viewed: 'Просмотрен', replied: 'Ответ', invited: 'Приглашение', rejected: 'Отказ', failed: 'Ошибка',
};

// ─── Root ─────────────────────────────────────────────────────────────────────

export function AutopilotPage() {
  const [settings, setSettings] = useLocalStorageState<Settings>('jp-autopilot', DEFAULTS);
  const [enabled, setEnabled] = useLocalStorageState<boolean>('jp-autopilot-on', false);
  const [savedAt, setSavedAt] = useState(0);

  const { data: resumes } = useResumes();
  const { data: sources } = useSources();
  const { data: funnelEnv } = useDashboardFunnel();
  const { data: applications } = useApplications();
  const search = useSearch();
  const [candidates, setCandidates] = useState<SearchItem[] | null>(null);
  const [candError, setCandError] = useState('');

  const defaultResume = (resumes ?? []).find((r) => r.is_default) ?? (resumes ?? [])[0] ?? null;
  const applyableSources = (sources ?? []).filter((s) => s.capabilities.can_apply);
  const sentTotal = funnelEnv?.data?.counts.sent ?? 0;

  const patch = (p: Partial<Settings>) => setSettings({ ...settings, ...p });

  function isSourceOn(name: string): boolean {
    return settings.sources[name] ?? false;
  }
  function toggleSource(name: string) {
    patch({ sources: { ...settings.sources, [name]: !isSourceOn(name) } });
  }
  function toggleStack(chip: string) {
    const has = settings.stack.includes(chip);
    patch({ stack: has ? settings.stack.filter((s) => s !== chip) : [...settings.stack, chip] });
  }

  async function findCandidates() {
    setCandError('');
    setCandidates(null);
    if (!defaultResume) { setCandError('Сначала создайте резюме в разделе «Резюме».'); return; }
    const source = applyableSources.find((s) => isSourceOn(s.name)) ?? applyableSources[0] ?? (sources ?? [])[0];
    if (!source) { setCandError('Нет доступных площадок.'); return; }
    try {
      const res = await search.mutateAsync({
        resume_id: defaultResume.id,
        source: source.name,
        role: settings.role || null,
        stack: settings.stack,
        salary_from: settings.salaryFrom ? Number(settings.salaryFrom) : null,
        is_remote: settings.remoteOnly ? true : null,
        limit: 6,
      });
      setCandidates(res.items);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : '';
      if (/402|llm|provider|ai[- ]?key|ключ/i.test(msg)) {
        setCandError('Нужен AI-ключ для скоринга. Добавьте провайдера в разделе «Источники».');
      } else if (/403|request failed|source|площад/i.test(msg)) {
        setCandError('Площадка пока недоступна - подключите её API-ключи в разделе «Источники».');
      } else {
        setCandError(msg || 'Не удалось подобрать вакансии. Попробуйте ещё раз.');
      }
    }
  }

  function save() {
    setSettings(settings);
    setSavedAt(Date.now());
  }

  const recent = (applications ?? []).slice(0, 6);

  return (
    <>
      <PageHeader
        crumb="Работа"
        title="Авто-отклики"
        sub={enabled ? 'авто-отправка включена' : 'настройте фильтры и подберите вакансии'}
      />

      {/* Honest status banner: no faked "12/30 sent" numbers. */}
      <Card className="ap-banner">
        <span className="ap-ic">{ICON.bolt}</span>
        <div>
          <div className="ap-t">Авто-отклики {enabled ? 'включены' : 'на паузе'}</div>
          <div className="ap-d">
            Отправлено всего: {sentTotal}. Движок авто-отправки выполняется на сервере; пока подбирайте и отправляйте вакансии вручную.
          </div>
        </div>
        <span style={{ flex: 1 }} />
        <span style={{ fontSize: 13, color: 'var(--muted)' }}>{enabled ? 'Активно' : 'Пауза'}</span>
        <Toggle checked={enabled} onChange={setEnabled} ariaLabel="Переключить авто-отправку" />
      </Card>

      <div className="ap-layout">
        {/* LEFT: config */}
        <div>
          <Card className="cfg">
            <h2>{ICON.filter}Фильтр вакансий</h2>
            <div className="desc">Автопилот рассматривает только вакансии под эти критерии.</div>
            <div className="form-grid2">
              <div className="input-wrap">
                <label className="input-label">Роль</label>
                <input className="input" value={settings.role} placeholder="напр. Backend Engineer" onChange={(e) => patch({ role: e.target.value })} />
              </div>
              <div className="input-wrap">
                <label className="input-label">Зарплата от, руб.</label>
                <input className="input" value={settings.salaryFrom} placeholder="200000" inputMode="numeric" onChange={(e) => patch({ salaryFrom: e.target.value.replace(/\D/g, '') })} />
              </div>
            </div>
            <div className="input-wrap" style={{ marginTop: 14 }}>
              <label className="input-label">Стек</label>
              <div className="stack-chips">
                {STACK_OPTIONS.map((chip) => (
                  <span key={chip} className={`schip${settings.stack.includes(chip) ? ' on' : ''}`} onClick={() => toggleStack(chip)} role="checkbox" aria-checked={settings.stack.includes(chip)} tabIndex={0} onKeyDown={(e) => e.key === 'Enter' && toggleStack(chip)}>
                    {chip}
                  </span>
                ))}
              </div>
            </div>
            <div className="set-row" style={{ marginTop: 8 }}>
              <div><div className="lbl">Только удалёнка</div></div>
              <Toggle checked={settings.remoteOnly} onChange={(v) => patch({ remoteOnly: v })} ariaLabel="Только удалённая работа" />
            </div>
          </Card>

          <Card className="cfg">
            <h2>{ICON.globe}Площадки для откликов</h2>
            <div className="desc">Откликаться можно только на источники с официальным API (can_apply).</div>
            <div className="src-row">
              {(sources ?? []).length === 0 && <div style={{ color: 'var(--muted)', fontSize: 13 }}>Загрузка площадок...</div>}
              {(sources ?? []).map((src) => {
                const canApply = src.capabilities.can_apply;
                const on = canApply && isSourceOn(src.name);
                return (
                  <label key={src.name} className={`src-opt${on ? ' on' : ''}`} style={!canApply ? { opacity: 0.55, cursor: 'not-allowed' } : undefined}>
                    <input type="checkbox" style={{ position: 'absolute', opacity: 0 }} checked={on} disabled={!canApply} onChange={() => toggleSource(src.name)} />
                    <span className="cbox">{on && <svg viewBox="0 0 24 24" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" style={{ width: 10, height: 10 }}><path d="M5 12l5 5L20 7" /></svg>}</span>
                    {src.name}
                    {!canApply && <span style={{ fontFamily: "'Geist Mono'", fontSize: 10, color: 'var(--faint)' }}>только чтение</span>}
                  </label>
                );
              })}
            </div>
          </Card>

          <Card className="cfg">
            <h2>{ICON.clock}Лимиты и анти-бан</h2>
            <div className="desc">Чтобы не словить блокировку площадки.</div>
            <label className="input-label">Откликов в сутки</label>
            <div className="limit-row">
              <span className="limit-val">{settings.dailyLimit}</span>
              <input type="range" min={5} max={100} value={settings.dailyLimit} onChange={(e) => patch({ dailyLimit: Number(e.target.value) })} style={{ flex: 1, accentColor: 'var(--accent)', height: 6 }} />
            </div>
            <div className="limit-hint">{ICON.warn}Безопасный диапазон 30-50 откликов в день.</div>
          </Card>

          <Card className="cfg">
            <h2>{ICON.mail}Тон сопроводительного</h2>
            <div className="desc">AI пишет письмо под каждую вакансию в выбранном тоне.</div>
            <div className="tone-seg">
              {TONES.map((t) => <button key={t} className={settings.tone === t ? 'act' : ''} onClick={() => patch({ tone: t })}>{t}</button>)}
            </div>
          </Card>

          <Card className="cfg">
            <h2>{ICON.repeat}Авто follow-up</h2>
            <div className="desc">Вежливое напоминание, если работодатель не ответил.</div>
            <div className="set-row">
              <div><div className="lbl">Включить напоминания</div></div>
              <Toggle checked={settings.followup.enabled} onChange={(v) => patch({ followup: { ...settings.followup, enabled: v } })} ariaLabel="Включить follow-up" />
            </div>
            <div className="set-row">
              <div><div className="lbl">Через сколько дней без ответа</div></div>
              <select className="input" style={{ width: 'auto', marginLeft: 'auto' }} value={settings.followup.days} onChange={(e) => patch({ followup: { ...settings.followup, days: e.target.value } })}>
                <option>3 дня</option><option>5 дней</option><option>7 дней</option>
              </select>
            </div>
            <div className="set-row">
              <div><div className="lbl">Режим</div><div className="hint">suggest - класть черновик; auto - отправлять самому</div></div>
              <div className="tone-seg" style={{ marginLeft: 'auto', flexShrink: 0 }}>
                {FU_MODES.map((m) => <button key={m} className={settings.followup.mode === m ? 'act' : ''} onClick={() => patch({ followup: { ...settings.followup, mode: m } })}>{m}</button>)}
              </div>
            </div>
          </Card>

          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: 10 }}>
            {savedAt > 0 && <span style={{ fontSize: 12.5, color: 'var(--ok)', fontFamily: "'Geist Mono', monospace" }}>Сохранено</span>}
            <button className="btn btn-ghost" onClick={() => { setSettings(DEFAULTS); setSavedAt(0); }}>Сбросить</button>
            <button className="btn btn-primary" onClick={save}>{ICON.check}Сохранить настройки</button>
          </div>
        </div>

        {/* RIGHT: real candidates + real dispatch log */}
        <aside className="right-col">
          <Card className="preview-card">
            <h3>Подходящие вакансии {candidates && <Badge tone="blue">{candidates.length}</Badge>}</h3>
            <div style={{ padding: '0 0 12px', color: 'var(--muted)', fontSize: 12.5 }}>
              {defaultResume ? <>Скоринг по резюме «{defaultResume.title}»</> : 'Нужно резюме для скоринга'}
            </div>
            <button className="btn btn-secondary btn-sm" onClick={findCandidates} disabled={search.isPending} style={{ width: '100%', justifyContent: 'center' }}>
              {ICON.search}{search.isPending ? 'Подбираю...' : 'Подобрать вакансии'}
            </button>
            {candError && <div style={{ marginTop: 10, fontSize: 12.5, color: 'var(--danger)' }}>{candError}</div>}
            <div style={{ marginTop: 12 }}>
              {candidates?.length === 0 && <div style={{ color: 'var(--muted)', fontSize: 13 }}>Под текущий фильтр ничего не найдено.</div>}
              {candidates?.map((c) => (
                <div key={`${c.source}-${c.external_id}`} className="cand">
                  <span className="clogo" style={{ background: 'var(--accent)' }}>{(c.company ?? c.source).slice(0, 2).toUpperCase()}</span>
                  <div style={{ minWidth: 0 }}>
                    <div className="cn">{c.title}</div>
                    <div className="cc">{c.company ?? c.source}</div>
                  </div>
                  <span className="cs"><Score value={c.score} /></span>
                </div>
              ))}
            </div>
          </Card>

          <Card className="log-card">
            <div className="log-head">
              <h3>Лог отправок</h3>
              <Badge tone="faint">недавние</Badge>
            </div>
            <div className="log">
              {recent.length === 0 ? (
                <div style={{ padding: '14px 20px', color: 'var(--muted)', fontSize: 13 }}>
                  Пока нет отправленных откликов. <Link to="/search" style={{ color: 'var(--accent)' }}>Найти вакансии</Link>
                </div>
              ) : recent.map((a) => {
                const v = parseVacancy(a.vacancy_ref);
                const cls = a.stage === 'failed' ? 'er' : a.stage === 'draft' ? 'q' : 'ok';
                return (
                  <div key={a.id} className="log-item">
                    <div className={`lic ${cls}`}>
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 14, height: 14 }}>
                        <path d={cls === 'er' ? 'M18 6 6 18M6 6l12 12' : cls === 'q' ? 'M12 7v5l3 2' : 'M5 12l5 5L20 7'} />
                      </svg>
                    </div>
                    <div style={{ minWidth: 0 }}>{v.title}{v.source ? <span style={{ color: 'var(--faint)' }}> · {v.source}</span> : null}</div>
                    <span className="lt">{STAGE_LABEL[a.stage] ?? a.stage}</span>
                  </div>
                );
              })}
            </div>
          </Card>
        </aside>
      </div>
    </>
  );
}
