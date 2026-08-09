import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/PageHeader';
import { Badge, Card, Score, Toggle } from '@/components/ui';
import { useResumes } from '@/lib/hooks/useResumes';
import { useSources } from '@/lib/hooks/useSources';
import {
  useAutopilotLog,
  useAutopilotSettings,
  useAutopilotStatus,
  useAutopilotTasks,
  useCreateTask,
  useDeleteTask,
  usePatchTask,
  useRunAutopilot,
  useUpdateAutopilotSettings,
} from '@/lib/hooks/useAutopilot';
import type { AutopilotCandidate, AutopilotSettings, CoverTone as ApiCoverTone, EngineMode } from '@/lib/api/autopilot';

// AutopilotPage - configures auto-apply and shows REAL data:
//   settings   : GET/PATCH /autopilot/settings
//   candidates : POST /autopilot/run mode=preview
//   log        : GET /applications (recent dispatches)
//   counters   : GET /applications/funnel

const STACK_OPTIONS = ['Python', 'FastAPI', 'PostgreSQL', 'Go', 'Docker', 'Celery', 'React', 'TypeScript'];
const TONES = ['Деловой', 'Дружелюбный', 'Краткий'] as const;
const FU_MODES = ['suggest', 'auto'] as const;
type FuMode = typeof FU_MODES[number];

interface SettingsDraft {
  enabled: boolean;
  resumeId: string | null;
  role: string;
  salaryFrom: string;
  location: string;
  experience: string;
  preferences: string;
  stack: string[];
  engineMode: EngineMode;
  includeKeywords: string;  // comma-separated in the UI
  excludeKeywords: string;  // comma-separated in the UI
  skipTests: boolean;
  coverTemplate: string;
  platformResumeHash: string;
  remoteOnly: boolean;
  dailyLimit: number;
  tone: UiCoverTone;
  sources: Record<string, boolean>;
  followup: { enabled: boolean; days: string; maxAttempts: string; mode: FuMode };
}

const csvToList = (s: string): string[] =>
  s.split(',').map((x) => x.trim()).filter(Boolean);
const listToCsv = (xs: string[]): string => (xs || []).join(', ');

const ENGINE_MODES: { key: EngineMode; title: string; desc: string }[] = [
  { key: 'algorithmic', title: 'Без ИИ (алгоритм)', desc: 'Поиск по ключевым словам, отбор по совпадению стека, шаблонное письмо.' },
  { key: 'ai_screening', title: 'ИИ-отбор', desc: 'Ключевые слова + ИИ судит релевантность и пишет письмо. Рекомендуется.' },
  { key: 'ai_tailored_resume', title: 'ИИ-резюме под вакансию', desc: 'ИИ переписывает резюме на hh под каждую вакансию и откликается им.' },
];

type UiCoverTone = typeof TONES[number];

const TONE_TO_API: Record<UiCoverTone, ApiCoverTone> = {
  Деловой: 'business',
  Дружелюбный: 'friendly',
  Краткий: 'brief',
};

const TONE_FROM_API: Record<ApiCoverTone, UiCoverTone> = {
  business: 'Деловой',
  friendly: 'Дружелюбный',
  brief: 'Краткий',
};

const DEFAULTS: SettingsDraft = {
  enabled: false,
  resumeId: null,
  role: '',
  salaryFrom: '',
  location: '',
  experience: '',
  preferences: '',
  stack: ['Python', 'FastAPI', 'PostgreSQL'],
  engineMode: 'ai_screening',
  includeKeywords: '',
  excludeKeywords: '',
  skipTests: true,
  coverTemplate: '',
  platformResumeHash: '',
  remoteOnly: true,
  dailyLimit: 30,
  tone: 'Деловой',
  sources: {},
  followup: { enabled: true, days: '5 дней', maxAttempts: '2', mode: 'suggest' },
};

function settingsToDraft(settings: AutopilotSettings): SettingsDraft {
  return {
    enabled: settings.enabled,
    resumeId: settings.resume_id,
    role: settings.role ?? '',
    salaryFrom: settings.salary_from === null ? '' : String(settings.salary_from),
    location: settings.location ?? '',
    experience: settings.experience ?? '',
    preferences: settings.preferences ?? '',
    stack: settings.stack,
    engineMode: settings.engine_mode,
    includeKeywords: listToCsv(settings.include_keywords),
    excludeKeywords: listToCsv(settings.exclude_keywords),
    skipTests: settings.skip_tests,
    coverTemplate: settings.cover_template ?? '',
    platformResumeHash: settings.autopilot_hh_resume_hash ?? '',
    remoteOnly: settings.remote_only,
    dailyLimit: settings.daily_limit,
    tone: TONE_FROM_API[settings.cover_tone],
    sources: Object.fromEntries(settings.sources.map((source) => [source, true])),
    followup: {
      enabled: settings.followup_enabled,
      days: `${settings.followup_days} дней`,
      maxAttempts: String(settings.followup_max_attempts),
      mode: settings.followup_mode,
    },
  };
}

function draftToSettings(draft: SettingsDraft): AutopilotSettings {
  return {
    enabled: draft.enabled,
    resume_id: draft.resumeId,
    role: draft.role.trim() || null,
    salary_from: draft.salaryFrom ? Number(draft.salaryFrom) : null,
    location: draft.location.trim() || null,
    experience: draft.experience || null,
    preferences: draft.preferences.trim() || null,
    stack: draft.stack,
    engine_mode: draft.engineMode,
    include_keywords: csvToList(draft.includeKeywords),
    exclude_keywords: csvToList(draft.excludeKeywords),
    skip_tests: draft.skipTests,
    cover_template: draft.coverTemplate.trim() || null,
    autopilot_hh_resume_hash: draft.platformResumeHash.trim() || null,
    remote_only: draft.remoteOnly,
    daily_limit: draft.dailyLimit,
    cover_tone: TONE_TO_API[draft.tone],
    sources: Object.entries(draft.sources).filter(([, enabled]) => enabled).map(([name]) => name),
    followup_enabled: draft.followup.enabled,
    followup_days: Number.parseInt(draft.followup.days, 10),
    followup_max_attempts: Number.parseInt(draft.followup.maxAttempts, 10),
    followup_mode: draft.followup.mode,
  };
}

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

const SKIP_LABEL: Record<string, string> = {
  ai_limit_calls: 'лимит AI-запросов',
  ai_limit_input: 'лимит AI-текста',
  ai_limit_output: 'лимит AI-ответов',
  consent_required: 'нужно согласие',
  daily_limit: 'дневной лимит',
  duplicate: 'дубликаты',
  llm_credential_missing: 'нет AI-ключа',
  not_relevant: 'не подходит',
  source_apply_failed: 'площадка отклонила',
  source_not_applyable: 'нет автоотклика',
};

function skipSummary(skipped: { reason: string }[]): string {
  if (skipped.length === 0) return '';
  const counts = skipped.reduce<Record<string, number>>((acc, item) => {
    acc[item.reason] = (acc[item.reason] ?? 0) + 1;
    return acc;
  }, {});
  return Object.entries(counts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 3)
    .map(([reason, count]) => `${SKIP_LABEL[reason] ?? reason}: ${count}`)
    .join(', ');
}

// ─── Root ─────────────────────────────────────────────────────────────────────

// ── Campaign tasks (target N applications, resume per platform) ────────────────

const TASK_ENGINES: { key: EngineMode; label: string }[] = [
  { key: 'ai_screening', label: 'ИИ-скрининг' },
  { key: 'algorithmic', label: 'Без ИИ' },
  { key: 'ai_tailored_resume', label: 'ИИ-резюме' },
];
const TASK_STATUS: Record<string, { label: string; tone: 'green' | 'warn' | 'faint' }> = {
  active: { label: 'идёт', tone: 'green' },
  paused: { label: 'пауза', tone: 'warn' },
  done: { label: 'готово', tone: 'faint' },
};

interface SrcLike { name: string; capabilities: { can_apply: boolean } }
interface ResLike { id: string; title: string }

function TasksSection({ sources, resumes }: { sources?: SrcLike[]; resumes?: ResLike[] }) {
  const { data: tasksResp } = useAutopilotTasks();
  const tasks = tasksResp?.data ?? [];
  const createTask = useCreateTask();
  const patchTask = usePatchTask();
  const deleteTask = useDeleteTask();
  const applyable = (sources ?? []).filter((s) => s.capabilities.can_apply);
  const resumeList = resumes ?? [];

  const [name, setName] = useState('Задача');
  const [target, setTarget] = useState(30);
  const [engine, setEngine] = useState<EngineMode>('ai_screening');
  const [picked, setPicked] = useState<Record<string, string>>({});

  function toggleSrc(src: string) {
    setPicked((p) => {
      const next = { ...p };
      if (src in next) delete next[src];
      else next[src] = resumeList[0]?.id ?? '';
      return next;
    });
  }
  function create() {
    const chosen = Object.keys(picked);
    if (!chosen.length || target < 1 || chosen.some((s) => !picked[s])) return;
    createTask.mutate(
      { name: name.trim() || 'Задача', target_count: target, sources: chosen, source_resumes: picked, engine_mode: engine },
      { onSuccess: () => setPicked({}) },
    );
  }
  const resumeTitle = (id: string) => resumeList.find((r) => r.id === id)?.title ?? id;

  return (
    <Card className="cfg">
      <h2>{ICON.bolt}Задачи на N откликов</h2>
      <div className="desc">Отклики до цели N, своё резюме на каждую платформу.</div>

      <div className="task-create">
        <div className="task-create-row">
          <input className="input" value={name} onChange={(e) => setName(e.target.value)} placeholder="Название задачи" />
          <div className="task-target">
            <span className="input-label" style={{ margin: 0 }}>Цель</span>
            <input className="input" type="number" min={1} max={500} value={target} onChange={(e) => setTarget(Number(e.target.value) || 1)} style={{ width: 80 }} />
          </div>
        </div>
        <div className="task-srcs">
          {applyable.length === 0 && <div style={{ color: 'var(--muted)', fontSize: 13 }}>Нет площадок с авто-откликом. Подключи их в «Веб-сессии».</div>}
          {applyable.map((src) => {
            const on = src.name in picked;
            return (
              <div key={src.name} className={`task-src${on ? ' on' : ''}`}>
                <label className="task-src-head">
                  <input type="checkbox" checked={on} onChange={() => toggleSrc(src.name)} />
                  {src.name}
                </label>
                {on && (
                  <select className="input" value={picked[src.name]} onChange={(e) => setPicked((p) => ({ ...p, [src.name]: e.target.value }))}>
                    <option value="">Выбери резюме…</option>
                    {resumeList.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
                  </select>
                )}
              </div>
            );
          })}
        </div>
        <div className="task-create-foot">
          <select className="input" value={engine} onChange={(e) => setEngine(e.target.value as EngineMode)} style={{ maxWidth: 190 }}>
            {TASK_ENGINES.map((m) => <option key={m.key} value={m.key}>{m.label}</option>)}
          </select>
          <button className="btn btn-primary btn-sm" onClick={create} disabled={createTask.isPending || !Object.keys(picked).length}>
            Создать задачу
          </button>
        </div>
      </div>

      <div className="task-list">
        {(tasks ?? []).length === 0 && <div style={{ color: 'var(--muted)', fontSize: 13, marginTop: 8 }}>Пока нет задач.</div>}
        {(tasks ?? []).map((t) => {
          const meta = TASK_STATUS[t.status] ?? TASK_STATUS.active;
          const pct = Math.min(100, Math.round((t.sent_count / Math.max(t.target_count, 1)) * 100));
          return (
            <div key={t.id} className="task-item">
              <div className="task-item-head">
                <b>{t.name}</b>
                <Badge tone={meta.tone}>{meta.label}</Badge>
                <span className="task-count mono">{t.sent_count}/{t.target_count}</span>
                <span style={{ flex: 1 }} />
                {t.status !== 'done' && (
                  <button className="btn btn-ghost btn-sm" onClick={() => patchTask.mutate({ id: t.id, payload: { status: t.status === 'active' ? 'paused' : 'active' } })}>
                    {t.status === 'active' ? 'Пауза' : 'Продолжить'}
                  </button>
                )}
                <button className="btn btn-ghost btn-sm" onClick={() => { if (window.confirm(`Удалить задачу «${t.name}»?`)) deleteTask.mutate(t.id); }}>Удалить</button>
              </div>
              <div className="task-bar"><div className="task-bar-fill" style={{ width: `${pct}%` }} /></div>
              <div className="task-item-srcs">
                {t.sources.map((s) => <span key={s} className="task-chip">{s}: {resumeTitle(t.source_resumes[s] ?? '')}</span>)}
              </div>
            </div>
          );
        })}
      </div>
    </Card>
  );
}

export function AutopilotPage() {
  const [settings, setSettings] = useState<SettingsDraft>(DEFAULTS);
  const [cfgTab, setCfgTab] = useState<'search' | 'campaigns' | 'delivery'>('search');
  const [savedAt, setSavedAt] = useState(0);
  const [settingsError, setSettingsError] = useState('');

  const { data: resumes } = useResumes();
  const { data: sources } = useSources();
  const { data: status } = useAutopilotStatus();
  const { data: apLog } = useAutopilotLog();
  const autopilotSettings = useAutopilotSettings();
  const updateSettings = useUpdateAutopilotSettings();
  const runAutopilot = useRunAutopilot();
  const [customInput, setCustomInput] = useState('');
  const [candidates, setCandidates] = useState<AutopilotCandidate[] | null>(null);
  const [candError, setCandError] = useState('');
  const [runMessage, setRunMessage] = useState('');

  const defaultResume = (resumes ?? []).find((r) => r.is_default) ?? (resumes ?? [])[0] ?? null;
  const selectedResume =
    (resumes ?? []).find((r) => r.id === settings.resumeId) ?? defaultResume;
  const sentTotal = status?.applied_total ?? 0;

  useEffect(() => {
    if (autopilotSettings.data) {
      setSettings(settingsToDraft(autopilotSettings.data));
      setSettingsError('');
    }
  }, [autopilotSettings.data]);

  const patch = (p: Partial<SettingsDraft>) => setSettings({ ...settings, ...p });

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

  function addCustomStack() {
    const trimmed = customInput.trim();
    if (trimmed && !settings.stack.includes(trimmed)) {
      toggleStack(trimmed);
    }
    setCustomInput('');
  }

  async function findCandidates() {
    setCandError('');
    setRunMessage('');
    setCandidates(null);
    try {
      await persistSettings();
      const res = await runAutopilot.mutateAsync({ mode: 'preview', limit: 6 });
      setCandidates(res.candidates);
      const reasons = skipSummary(res.skipped);
      if (res.skipped.length > 0) {
        setRunMessage(`Пропущено: ${res.skipped.length}${reasons ? ` (${reasons})` : ''}.`);
      }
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

  async function save() {
    try {
      await persistSettings();
    } catch {
      // persistSettings already surfaces the error in the banner.
    }
  }

  async function persistSettings() {
    setSettingsError('');
    try {
      const saved = await updateSettings.mutateAsync(draftToSettings(settings));
      setSettings(settingsToDraft(saved));
      setSavedAt(Date.now());
      return saved;
    } catch (err: unknown) {
      setSettingsError(err instanceof Error ? err.message : 'Не удалось сохранить настройки.');
      throw err;
    }
  }

  async function toggleEnabled(value: boolean) {
    const prev = settings;
    setSettings({ ...settings, enabled: value });
    setSettingsError('');
    try {
      const saved = await updateSettings.mutateAsync({ enabled: value });
      setSettings(settingsToDraft(saved));
    } catch (err: unknown) {
      setSettings(prev);
      setSettingsError(err instanceof Error ? err.message : 'Не удалось переключить автопилот.');
    }
  }

  async function run(mode: 'draft' | 'send') {
    setCandError('');
    setRunMessage('');
    try {
      await persistSettings();
      const res = await runAutopilot.mutateAsync({ mode, limit: 6 });
      setCandidates(res.candidates);
      const action = mode === 'draft' ? 'Черновиков' : 'Отправлено';
      const reasons = skipSummary(res.skipped);
      setRunMessage(`${action}: ${res.applications.length}. Пропущено: ${res.skipped.length}${reasons ? ` (${reasons})` : ''}.`);
    } catch (err: unknown) {
      setCandError(err instanceof Error ? err.message : 'Не удалось выполнить запуск.');
    }
  }

  const recent = (apLog ?? []).slice(0, 6);

  return (
    <>
      <PageHeader
        crumb="Работа"
        title="Авто-отклики"
        sub={settings.enabled ? 'авто-отправка включена' : 'настройте фильтры и подберите вакансии'}
      />

      <Card className="ap-banner">
        <span className="ap-ic">{ICON.bolt}</span>
        <div>
          <div className="ap-t">Авто-отклики {settings.enabled ? 'включены' : 'на паузе'}</div>
          <div className="ap-d">
            {autopilotSettings.isLoading
              ? 'Загружаю настройки...'
              : status
                ? `Сегодня: ${status.sent_today}/${status.daily_limit} - осталось ${status.remaining_today}. Отправлено всего: ${sentTotal}.`
                : `Отправлено всего: ${sentTotal}. Настройки и запуск выполняются на сервере.`}
          </div>
          {(settingsError || autopilotSettings.isError) && (
            <div style={{ marginTop: 6, fontSize: 12.5, color: 'var(--danger)' }}>
              {settingsError || 'Не удалось загрузить настройки автопилота.'}
            </div>
          )}
        </div>
        <span style={{ flex: 1 }} />
        <span style={{ fontSize: 13, color: 'var(--muted)' }}>{settings.enabled ? 'Активно' : 'Пауза'}</span>
        <Toggle checked={settings.enabled} onChange={toggleEnabled} ariaLabel="Переключить авто-отправку" />
      </Card>

      <div className="ap-layout">
        {/* LEFT: config, grouped into tabs so it isn't one endless scroll */}
        <div>
          <div className="mon-tabs ap-cfg-tabs">
            <button className={`mon-tab${cfgTab === 'search' ? ' act' : ''}`} onClick={() => setCfgTab('search')}>Поиск и отбор</button>
            <button className={`mon-tab${cfgTab === 'campaigns' ? ' act' : ''}`} onClick={() => setCfgTab('campaigns')}>Задачи</button>
            <button className={`mon-tab${cfgTab === 'delivery' ? ' act' : ''}`} onClick={() => setCfgTab('delivery')}>Отправка и письмо</button>
          </div>

          {cfgTab === 'search' && (
          <Card className="cfg">
            <h2>{ICON.filter}Фильтр вакансий</h2>
            <div className="desc">Автопилот рассматривает только вакансии под эти критерии.</div>
            <div className="input-wrap" style={{ marginBottom: 14 }}>
              <label className="input-label">Резюме для откликов</label>
              <select
                className="input"
                value={settings.resumeId ?? defaultResume?.id ?? ''}
                onChange={(e) => patch({ resumeId: e.target.value || null })}
              >
                {(resumes ?? []).length === 0 && (
                  <option value="">Нет резюме — создайте на странице «Резюме»</option>
                )}
                {(resumes ?? []).map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.title}{r.is_default ? ' — по умолчанию' : ''}
                  </option>
                ))}
              </select>
              <div style={{ fontSize: 11.5, color: 'var(--muted)', marginTop: 5 }}>
                Используется для поиска, скоринга и откликов. Разные резюме = разные кандидаты
                (дубли считаются отдельно для каждого).
              </div>
            </div>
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
            <div className="form-grid2" style={{ marginTop: 14 }}>
              <div className="input-wrap">
                <label className="input-label">Опыт</label>
                <select className="input" value={settings.experience} onChange={(e) => patch({ experience: e.target.value })}>
                  <option value="">Не важно</option>
                  <option value="noExperience">Нет опыта</option>
                  <option value="between1And3">1–3 года</option>
                  <option value="between3And6">3–6 лет</option>
                  <option value="moreThan6">Более 6 лет</option>
                </select>
              </div>
              <div className="input-wrap">
                <label className="input-label">Регион</label>
                <select className="input" value={settings.location} onChange={(e) => patch({ location: e.target.value })}>
                  <option value="">Любой</option>
                  <option value="113">Вся Россия</option>
                  <option value="1">Москва</option>
                  <option value="2">Санкт-Петербург</option>
                  <option value="4">Новосибирск</option>
                  <option value="3">Екатеринбург</option>
                  <option value="88">Казань</option>
                  <option value="66">Нижний Новгород</option>
                  <option value="40">Казахстан</option>
                </select>
              </div>
            </div>
            <div className="input-wrap" style={{ marginTop: 14 }}>
              <label className="input-label">Режим работы</label>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 8 }}>
                {ENGINE_MODES.map((m) => (
                  <div
                    key={m.key}
                    role="radio"
                    aria-checked={settings.engineMode === m.key}
                    tabIndex={0}
                    onClick={() => patch({ engineMode: m.key })}
                    onKeyDown={(e) => e.key === 'Enter' && patch({ engineMode: m.key })}
                    style={{
                      cursor: 'pointer', borderRadius: 8, padding: '10px 12px',
                      border: `1.5px solid ${settings.engineMode === m.key ? 'var(--accent)' : 'var(--border)'}`,
                      background: settings.engineMode === m.key ? 'var(--accent-soft, rgba(99,102,241,0.08))' : 'var(--surface1)',
                    }}
                  >
                    <div style={{ fontWeight: 600, fontSize: 13 }}>{m.title}</div>
                    <div style={{ fontSize: 11.5, color: 'var(--muted)', marginTop: 3 }}>{m.desc}</div>
                  </div>
                ))}
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginTop: 14 }}>
              <div className="input-wrap">
                <label className="input-label">Ключевые слова (через запятую)</label>
                <input
                  className="input"
                  value={settings.includeKeywords}
                  placeholder="python, backend, fastapi"
                  onChange={(e) => patch({ includeKeywords: e.target.value })}
                />
                <div style={{ fontSize: 11.5, color: 'var(--muted)', marginTop: 5 }}>
                  Ищем и оставляем вакансии, где встречается хотя бы одно слово.
                </div>
              </div>
              <div className="input-wrap">
                <label className="input-label">Слова-исключения (через запятую)</label>
                <input
                  className="input"
                  value={settings.excludeKeywords}
                  placeholder="преподаватель, 1с, gamedev, lead"
                  onChange={(e) => patch({ excludeKeywords: e.target.value })}
                />
                <div style={{ fontSize: 11.5, color: 'var(--muted)', marginTop: 5 }}>
                  Алгоритм отсекает вакансии с этими словами в названии/описании.
                </div>
              </div>
            </div>

            <label style={{ display: 'flex', alignItems: 'center', gap: 8, marginTop: 12, cursor: 'pointer', fontSize: 13 }}>
              <input type="checkbox" checked={settings.skipTests} onChange={(e) => patch({ skipTests: e.target.checked })} />
              Пропускать вакансии с обязательным тестом/анкетой
            </label>

            {settings.engineMode === 'algorithmic' && (
              <div className="input-wrap" style={{ marginTop: 14 }}>
                <label className="input-label">Шаблон сопроводительного (без ИИ)</label>
                <textarea
                  className="input"
                  style={{ minHeight: 90, resize: 'vertical', fontFamily: 'inherit' }}
                  value={settings.coverTemplate}
                  placeholder={'Здравствуйте! Интересна вакансия {vacancy_title} в {company}. Владею стеком: {skills}.'}
                  onChange={(e) => patch({ coverTemplate: e.target.value })}
                />
                <div style={{ fontSize: 11.5, color: 'var(--muted)', marginTop: 5 }}>
                  Плейсхолдеры: {'{vacancy_title}'} {'{company}'} {'{role}'} {'{skills}'}. Пусто — используется стандартный текст.
                </div>
              </div>
            )}

            {settings.engineMode === 'ai_tailored_resume' && (
              <div className="input-wrap" style={{ marginTop: 12 }}>
                <label className="input-label">hh-резюме для автопилота (отдельное)</label>
                <input
                  className="input"
                  value={settings.platformResumeHash}
                  placeholder="hash резюме на hh (напр. a5bbe0bf…)"
                  onChange={(e) => patch({ platformResumeHash: e.target.value.trim() })}
                />
                <div style={{ fontSize: 11.5, color: 'var(--muted)', marginTop: 5 }}>
                  ИИ переписывает <b>именно это</b> резюме под каждую вакансию и откликается им —
                  ваши личные резюме не трогаются. Укажите hash <b>отдельного</b> резюме на hh
                  (создайте его специально для автопилота). Пусто — берётся выбранное выше резюме.
                </div>
              </div>
            )}

            <div className="input-wrap" style={{ marginTop: 14 }}>
              <label className="input-label">Доп. пожелания для ИИ</label>
              <textarea
                className="input"
                style={{ minHeight: 70, resize: 'vertical', fontFamily: 'inherit' }}
                value={settings.preferences}
                placeholder="напр. продуктовые компании, без крипты и гемблинга, готовность к финтеху"
                onChange={(e) => patch({ preferences: e.target.value })}
              />
              <div style={{ fontSize: 11.5, color: 'var(--muted)', marginTop: 5 }}>
                ИИ учитывает это при отборе вакансий — наравне с резюме.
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
                {settings.stack.filter((s) => !STACK_OPTIONS.includes(s)).map((chip) => (
                  <span key={chip} className="schip on" style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                    {chip}
                    <button
                      type="button"
                      onClick={() => toggleStack(chip)}
                      style={{ background: 'none', border: 'none', color: 'inherit', cursor: 'pointer', padding: '0 2px', fontSize: 14, lineHeight: 1 }}
                      aria-label={`Удалить ${chip}`}
                    >x</button>
                  </span>
                ))}
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginTop: 8 }}>
                <input
                  className="input"
                  style={{ background: 'var(--surface1)', border: '1px solid var(--border)', color: 'var(--ink)', borderRadius: 6, padding: '4px 10px', fontSize: 13, flex: 1 }}
                  placeholder="Добавить технологию..."
                  value={customInput}
                  onChange={(e) => setCustomInput(e.target.value)}
                  onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addCustomStack(); } }}
                />
                <button
                  type="button"
                  onClick={addCustomStack}
                  style={{ background: 'var(--surface1)', border: '1px solid var(--border)', color: 'var(--ink)', borderRadius: 6, padding: '4px 10px', fontSize: 13, cursor: 'pointer', flexShrink: 0 }}
                  aria-label="Добавить технологию"
                >+</button>
              </div>
            </div>
            <div className="set-row" style={{ marginTop: 8 }}>
              <div><div className="lbl">Только удалёнка</div></div>
              <Toggle checked={settings.remoteOnly} onChange={(v) => patch({ remoteOnly: v })} ariaLabel="Только удалённая работа" />
            </div>
          </Card>
          )}

          {cfgTab === 'campaigns' && (<>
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

          <TasksSection sources={sources} resumes={resumes} />
          </>)}

          {cfgTab === 'delivery' && (<>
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
              <input
                type="number"
                className="input"
                style={{ width: 80, marginLeft: 'auto' }}
                min={1}
                max={60}
                value={Number.parseInt(settings.followup.days, 10) || 5}
                onChange={(e) => patch({ followup: { ...settings.followup, days: `${e.target.value} дней` } })}
              />
            </div>
            <div className="set-row">
              <div><div className="lbl">Режим</div><div className="hint">suggest - класть черновик; auto - отправлять самому</div></div>
              <div className="tone-seg" style={{ marginLeft: 'auto', flexShrink: 0 }}>
                {FU_MODES.map((m) => <button key={m} className={settings.followup.mode === m ? 'act' : ''} onClick={() => patch({ followup: { ...settings.followup, mode: m } })}>{m}</button>)}
              </div>
            </div>
          </Card>
          </>)}

          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: 10, marginTop: 14 }}>
            {savedAt > 0 && <span style={{ fontSize: 12.5, color: 'var(--ok)', fontFamily: "'Geist Mono', monospace" }}>Сохранено</span>}
            <button className="btn btn-ghost" onClick={() => { setSettings(DEFAULTS); setSavedAt(0); }}>Сбросить</button>
            <button className="btn btn-primary" onClick={save} disabled={updateSettings.isPending}>{ICON.check}{updateSettings.isPending ? 'Сохраняю...' : 'Сохранить настройки'}</button>
          </div>
        </div>

        {/* RIGHT: real candidates + real dispatch log */}
        <aside className="right-col">
          <Card className="preview-card">
            <h3>Подходящие вакансии {candidates && <Badge tone="blue">{candidates.length}</Badge>}</h3>
            <div style={{ padding: '0 0 12px', color: 'var(--muted)', fontSize: 12.5 }}>
              {selectedResume ? <>Скоринг по резюме «{selectedResume.title}»</> : 'Нужно резюме для скоринга'}
            </div>
            <button className="btn btn-secondary btn-sm" onClick={findCandidates} disabled={runAutopilot.isPending} style={{ width: '100%', justifyContent: 'center' }}>
              {runAutopilot.isPending ? <><span className="btn-spin" />Ищу вакансии...</> : <>{ICON.search}Подобрать вакансии</>}
            </button>
            {candidates && candidates.length > 0 && (
              <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
                <button className="btn btn-ghost btn-sm" onClick={() => run('draft')} disabled={runAutopilot.isPending} style={{ flex: 1, justifyContent: 'center' }}>Черновики</button>
                <button className="btn btn-primary btn-sm" onClick={() => run('send')} disabled={runAutopilot.isPending} style={{ flex: 1, justifyContent: 'center' }}>Отправить</button>
              </div>
            )}
            {candError && <div style={{ marginTop: 10, fontSize: 12.5, color: 'var(--danger)' }}>{candError}</div>}
            {runMessage && <div style={{ marginTop: 10, fontSize: 12.5, color: 'var(--muted)' }}>{runMessage}</div>}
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
                const parsed = parseVacancy(a.vacancy_ref);
                const displayTitle = a.vacancy_title ?? parsed.title;
                const displaySource = a.vacancy_title ? '' : parsed.source;
                const cls = a.stage === 'failed' ? 'er' : a.stage === 'draft' ? 'q' : 'ok';
                return (
                  <div key={a.id} className="log-item">
                    <div className={`lic ${cls}`}>
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 14, height: 14 }}>
                        <path d={cls === 'er' ? 'M18 6 6 18M6 6l12 12' : cls === 'q' ? 'M12 7v5l3 2' : 'M5 12l5 5L20 7'} />
                      </svg>
                    </div>
                    <div style={{ minWidth: 0 }}>
                      {displayTitle}
                      {displaySource ? <span style={{ color: 'var(--faint)' }}> · {displaySource}</span> : null}
                    </div>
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
