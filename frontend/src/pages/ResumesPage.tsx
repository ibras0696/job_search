import { useEffect, useMemo, useRef, useState } from 'react';
import { PageHeader } from '@/components/PageHeader';
import { useAuth } from '@/contexts/AuthContext';
import { useDevice } from '@/contexts/DeviceContext';
import { useCallbackRef } from '@/lib/hooks/useCallbackRef';
import {
  useResumes,
  useCreateResume,
  useUpdateResume,
  useDeleteResume,
  useAnalyzeResume,
  useAuthorResume,
  useResumePlatforms,
  usePlatformResumes,
  usePullPlatform,
  useImportPlatform,
  usePushPlatform,
} from '@/lib/hooks/useResumes';
import type { Resume, PlatformResumeView } from '@/lib/api/resumes';

// ResumesPage -- structured resume builder mirroring design/app/resumes.html.
// Editor (contacts/skills/experience/education) + live paper preview (pretty/ATS)
// + template gallery + client-side ATS score + AI analyze.
// Structured data is persisted in resume.meta via PATCH /api/v1/resumes/{id}
// (the backend stores meta as an opaque dict). raw_text is kept in sync so the
// AI-analyze endpoint, which reads raw_text, has content to work with.

// ─── Structured meta model (stored in resume.meta) ────────────────────────────

interface Contacts {
  name: string;
  role: string;
  email: string;
  phone: string;
  location: string;
  github: string;
}
interface ExpItem {
  id: string;
  title: string;
  company: string;
  period: string;
  location: string;
  description: string;
}
interface EduItem {
  id: string;
  school: string;
  degree: string;
  period: string;
}
type TemplateId = 'minimal' | 'sidebar' | 'center';
interface ResumeMeta {
  contacts: Contacts;
  skills: string[];
  experience: ExpItem[];
  education: EduItem[];
  template: TemplateId;
  accent: string;
}

const ACCENTS = ['#2f6bff', '#16b364', '#d97757', '#7c3aed', '#0f172a'];

const uid = () => Math.random().toString(36).slice(2, 9);

function emptyMeta(fallback?: { name?: string; email?: string }): ResumeMeta {
  return {
    contacts: {
      name: fallback?.name ?? '',
      role: '',
      email: fallback?.email ?? '',
      phone: '',
      location: '',
      github: '',
    },
    skills: [],
    experience: [],
    education: [],
    template: 'minimal',
    accent: ACCENTS[0],
  };
}

// Coerce whatever is stored in resume.meta into a complete ResumeMeta.
function readMeta(resume: Resume, fallback?: { name?: string; email?: string }): ResumeMeta {
  const base = emptyMeta(fallback);
  const m = (resume.meta ?? {}) as Partial<ResumeMeta> & Record<string, unknown>;
  return {
    contacts: { ...base.contacts, ...(m.contacts as Contacts | undefined) },
    skills: Array.isArray(m.skills) ? (m.skills as string[]) : base.skills,
    experience: Array.isArray(m.experience) ? (m.experience as ExpItem[]) : base.experience,
    education: Array.isArray(m.education) ? (m.education as EduItem[]) : base.education,
    template: (m.template as TemplateId) ?? base.template,
    accent: (m.accent as string) ?? base.accent,
  };
}

// Render the structured resume to plain text -- this is what we store in
// raw_text and what the AI-analyze endpoint consumes.
function metaToRawText(title: string, m: ResumeMeta): string {
  const lines: string[] = [];
  const c = m.contacts;
  if (c.name) lines.push(c.name);
  if (c.role) lines.push(c.role);
  const contactLine = [c.email, c.phone, c.location, c.github].filter(Boolean).join(' | ');
  if (contactLine) lines.push(contactLine);
  if (m.skills.length) lines.push('', 'Навыки: ' + m.skills.join(', '));
  if (m.experience.length) {
    lines.push('', 'Опыт работы:');
    for (const e of m.experience) {
      lines.push(`- ${[e.title, e.company].filter(Boolean).join(' / ')} (${e.period}${e.location ? ', ' + e.location : ''})`);
      if (e.description) lines.push(`  ${e.description}`);
    }
  }
  if (m.education.length) {
    lines.push('', 'Образование:');
    for (const ed of m.education) {
      lines.push(`- ${[ed.degree, ed.school].filter(Boolean).join(', ')} (${ed.period})`);
    }
  }
  return lines.join('\n') || title;
}

// ─── Client-side ATS heuristic ────────────────────────────────────────────────

interface AtsIssue {
  ok: boolean;
  text: string;
}
interface AtsResult {
  score: number;
  issues: AtsIssue[];
}

function computeAts(m: ResumeMeta): AtsResult {
  const issues: AtsIssue[] = [];
  let score = 100;

  issues.push({ ok: true, text: 'Одноколоночная структура - ATS прочитает' });
  issues.push({ ok: true, text: 'Стандартные заголовки секций' });

  if (m.education.length === 0) {
    score -= 12;
    issues.push({ ok: false, text: 'Добавьте раздел «Образование» - его ищут парсеры' });
  }
  if (m.skills.length < 4) {
    score -= 10;
    issues.push({ ok: false, text: 'Укажите минимум 4-6 ключевых навыков' });
  }
  const noDesc = m.experience.some((e) => !e.description.trim());
  if (m.experience.length === 0) {
    score -= 15;
    issues.push({ ok: false, text: 'Добавьте хотя бы одно место работы' });
  } else if (noDesc) {
    score -= 8;
    issues.push({ ok: false, text: 'У каждого опыта должно быть описание' });
  }
  const hasNumbers = m.experience.some((e) => /\d/.test(e.description));
  if (m.experience.length > 0 && !hasNumbers) {
    score -= 8;
    issues.push({ ok: false, text: 'Добавьте измеримые результаты (числа, %, метрики)' });
  }
  if (!m.contacts.github.trim()) {
    score -= 6;
    issues.push({ ok: false, text: 'Добавьте ссылку на GitHub или портфолио' });
  }
  if (m.contacts.phone && !/^\+\d/.test(m.contacts.phone.trim())) {
    score -= 5;
    issues.push({ ok: false, text: 'Телефон в формате +7... парсится надёжнее' });
  }
  score = Math.max(40, Math.min(100, score));
  return { score, issues };
}

// ─── Icons (inline, matching the design) ──────────────────────────────────────

const I = {
  doc: <path d="M4 4h16v16H4z M8 9h8M8 13h8M8 17h5" strokeLinecap="round" />,
  user: <><circle cx="12" cy="8" r="4" /><path d="M4 21c0-4 4-6 8-6s8 2 8 6" strokeLinecap="round" /></>,
  star: <path d="M12 2l3 7h7l-5.5 4 2 7L12 16l-6.5 4 2-7L2 9h7l3-7Z" strokeLinejoin="round" />,
  case: <><rect x="3" y="7" width="18" height="13" rx="2" /><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" strokeLinecap="round" /></>,
  cap: <path d="M22 10L12 5 2 10l10 5 10-5ZM6 12v5c0 1 3 3 6 3s6-2 6-3v-5" strokeLinecap="round" strokeLinejoin="round" />,
  bolt: <path d="M13 3L4 14h7l-1 7 10-12h-7l0-6Z" strokeLinecap="round" strokeLinejoin="round" />,
  up: <><path d="M12 16V4M7 9l5-5 5 5" strokeLinecap="round" strokeLinejoin="round" /><path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2" strokeLinecap="round" /></>,
  plus: <path d="M12 5v14M5 12h14" strokeLinecap="round" />,
  x: <path d="M6 6l12 12M18 6L6 18" strokeLinecap="round" />,
  trash: <path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6" strokeLinecap="round" strokeLinejoin="round" />,
  check: <path d="M5 12l5 5L20 7" strokeLinecap="round" strokeLinejoin="round" />,
  warn: <path d="M12 9v6M12 18h.01" strokeLinecap="round" />,
  download: <><path d="M12 3v12M8 11l4 4 4-4" strokeLinecap="round" strokeLinejoin="round" /><path d="M4 19h16" strokeLinecap="round" /></>,
  smile: <><circle cx="12" cy="12" r="9" /><path d="M8 14s1.5 2 4 2 4-2 4-2M9 9h.01M15 9h.01" strokeLinecap="round" /></>,
  grid: <path d="M4 4h16v16H4z M8 9h8M8 13h8M8 17h5" strokeLinecap="round" />,
};
function Svg({ children, w = 17 }: { children: React.ReactNode; w?: number }) {
  return (
    <svg viewBox="0 0 24 24" width={w} height={w} fill="none" stroke="currentColor" strokeWidth={2}>
      {children}
    </svg>
  );
}

// ─── Editor sub-sections ──────────────────────────────────────────────────────

function ContactsCard({ c, onChange }: { c: Contacts; onChange: (next: Contacts) => void }) {
  const field = (key: keyof Contacts, label: string, placeholder = '') => (
    <div className="input-wrap">
      <label className="input-label">{label}</label>
      <input
        className="input"
        value={c[key]}
        placeholder={placeholder}
        onChange={(e) => onChange({ ...c, [key]: e.target.value })}
      />
    </div>
  );
  return (
    <div className="card ed-card">
      <h2><Svg>{I.user}</Svg>Контакты</h2>
      <div className="form-grid2">
        {field('name', 'Имя', 'Ибрагим Алиев')}
        {field('role', 'Должность', 'Backend Engineer')}
        {field('email', 'Email', 'you@example.com')}
        {field('phone', 'Телефон', '+7 905 000-00-00')}
        {field('location', 'Локация', 'Москва')}
        {field('github', 'GitHub / портфолио', 'github.com/username')}
      </div>
    </div>
  );
}

// Popular skills suggested based on the role field
const SKILL_SUGGESTIONS: Record<string, string[]> = {
  backend:   ['Python', 'FastAPI', 'Django', 'PostgreSQL', 'Redis', 'Docker', 'Celery', 'REST API', 'gRPC', 'SQL'],
  frontend:  ['React', 'TypeScript', 'JavaScript', 'CSS', 'Vite', 'TailwindCSS', 'Next.js', 'HTML', 'Webpack', 'Figma'],
  fullstack: ['Python', 'React', 'TypeScript', 'PostgreSQL', 'Docker', 'Redis', 'REST API', 'Git', 'Linux', 'SQL'],
  devops:    ['Docker', 'Kubernetes', 'CI/CD', 'Terraform', 'Linux', 'Ansible', 'Prometheus', 'Grafana', 'AWS', 'Nginx'],
  data:      ['Python', 'Pandas', 'NumPy', 'SQL', 'Spark', 'Airflow', 'ML', 'scikit-learn', 'Jupyter', 'dbt'],
  mobile:    ['Swift', 'Kotlin', 'React Native', 'Flutter', 'iOS', 'Android', 'Xcode', 'Firebase', 'REST API', 'Git'],
  default:   ['Git', 'Docker', 'Linux', 'SQL', 'REST API', 'Agile', 'Jira', 'CI/CD', 'Python', 'TypeScript'],
};

function getSkillSuggestions(role: string): string[] {
  const r = role.toLowerCase();
  if (r.includes('backend') || r.includes('бэк') || r.includes('бек')) return SKILL_SUGGESTIONS.backend;
  if (r.includes('frontend') || r.includes('фронт')) return SKILL_SUGGESTIONS.frontend;
  if (r.includes('fullstack') || r.includes('фулл')) return SKILL_SUGGESTIONS.fullstack;
  if (r.includes('devops') || r.includes('деволс')) return SKILL_SUGGESTIONS.devops;
  if (r.includes('data') || r.includes('аналитик') || r.includes('ml')) return SKILL_SUGGESTIONS.data;
  if (r.includes('mobile') || r.includes('мобил') || r.includes('ios') || r.includes('android')) return SKILL_SUGGESTIONS.mobile;
  return SKILL_SUGGESTIONS.default;
}

function SkillsCard({ skills, role, onChange }: { skills: string[]; role: string; onChange: (next: string[]) => void }) {
  const [input, setInput] = useState('');
  const inputRef = useRef<HTMLInputElement>(null);

  function addRaw(raw: string) {
    const incoming = raw
      .split(/[,;\n]+/)
      .map((s) => s.trim())
      .filter((s) => s.length > 0 && !skills.includes(s));
    if (incoming.length) onChange([...skills, ...incoming]);
  }

  function commitInput() {
    if (!input.trim()) return;
    addRaw(input);
    setInput('');
  }

  function onKeyDown(e: React.KeyboardEvent) {
    if (e.key === 'Enter' || e.key === ',') { e.preventDefault(); commitInput(); }
    if (e.key === 'Backspace' && !input && skills.length) {
      onChange(skills.slice(0, -1));
    }
  }

  const suggestions = getSkillSuggestions(role).filter((s) => !skills.includes(s));

  return (
    <div className="card ed-card">
      <h2><Svg>{I.star}</Svg>Навыки<span className="sp" /><span style={{ fontSize: 11.5, fontWeight: 400, color: 'var(--muted)', fontFamily: 'inherit' }}>{skills.length} добавлено</span></h2>

      {/* Tag display */}
      {skills.length > 0 && (
        <div className="skill-edit" style={{ marginBottom: 12 }}>
          {skills.map((s) => (
            <span className="skill-tag" key={s}>
              {s}
              <span className="x" onClick={() => onChange(skills.filter((x) => x !== s))}>
                <Svg w={11}>{I.x}</Svg>
              </span>
            </span>
          ))}
        </div>
      )}

      {/* Multi-add input */}
      <div className="skill-input-row" onClick={() => inputRef.current?.focus()}>
        <input
          ref={inputRef}
          className="skill-inline-input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={onKeyDown}
          onBlur={commitInput}
          placeholder={skills.length ? 'Добавить ещё (через запятую)…' : 'Python, TypeScript, Docker…'}
        />
        {input.trim() && (
          <button className="btn btn-primary btn-sm" onMouseDown={(e) => { e.preventDefault(); commitInput(); }}>
            Добавить
          </button>
        )}
      </div>
      <div style={{ fontSize: 11.5, color: 'var(--muted)', marginTop: 5 }}>
        Вставьте сразу несколько через запятую · Enter — добавить
      </div>

      {/* Suggestions */}
      {suggestions.length > 0 && (
        <div style={{ marginTop: 14 }}>
          <div style={{ fontSize: 11, color: 'var(--muted)', textTransform: 'uppercase', letterSpacing: '.08em', fontWeight: 600, marginBottom: 8 }}>
            Популярные для «{role || 'вашей роли'}»
          </div>
          <div className="skill-sugg">
            {suggestions.slice(0, 8).map((s) => (
              <button key={s} className="skill-sugg-btn" onClick={() => onChange([...skills, s])}>
                + {s}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// Structured period picker: month + year for start/end + "по наст. время", so the
// user picks dates instead of typing free text. Composes back to the canonical
// ``period`` string (year-based, so hh/superjob mappings keep working) and parses
// an existing string on load.
const MONTHS = [
  'Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь',
  'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь',
];
const YEARS = Array.from({ length: 46 }, (_, i) => String(new Date().getFullYear() + 1 - i));

interface ParsedPeriod { sm: string; sy: string; em: string; ey: string; present: boolean }

function parsePeriod(period: string): ParsedPeriod {
  const [rawStart = '', rawEnd = ''] = period.split(/[—–-]/).map((s) => s.trim());
  const present = /наст|present|now/i.test(rawEnd) || (!!rawStart && !rawEnd && /наст/i.test(period));
  const part = (s: string) => ({
    m: MONTHS.find((mo) => s.toLowerCase().includes(mo.toLowerCase())) ?? '',
    y: (s.match(/(19|20)\d{2}/) ?? [''])[0],
  });
  const start = part(rawStart);
  const end = present ? { m: '', y: '' } : part(rawEnd);
  return { sm: start.m, sy: start.y, em: end.m, ey: end.y, present };
}

function composePeriod(p: ParsedPeriod): string {
  const start = [p.sm, p.sy].filter(Boolean).join(' ');
  const end = p.present ? 'по наст. время' : [p.em, p.ey].filter(Boolean).join(' ');
  if (!start && !end) return '';
  return end ? `${start} — ${end}` : start;
}

function PeriodSelects({ m, y, onM, onY }: { m: string; y: string; onM: (v: string) => void; onY: (v: string) => void }) {
  return (
    <>
      <select className="input period-sel" value={m} onChange={(e) => onM(e.target.value)}>
        <option value="">Месяц</option>
        {MONTHS.map((mo) => <option key={mo} value={mo}>{mo}</option>)}
      </select>
      <select className="input period-sel" value={y} onChange={(e) => onY(e.target.value)}>
        <option value="">Год</option>
        {YEARS.map((yr) => <option key={yr} value={yr}>{yr}</option>)}
      </select>
    </>
  );
}

function PeriodPicker({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  const p = parsePeriod(value || '');
  const set = (patch: Partial<ParsedPeriod>) => onChange(composePeriod({ ...p, ...patch }));
  return (
    <div className="input-wrap">
      <label className="input-label">Период</label>
      <div className="period-row">
        <PeriodSelects m={p.sm} y={p.sy} onM={(v) => set({ sm: v })} onY={(v) => set({ sy: v })} />
        <span className="period-dash">—</span>
        {p.present ? (
          <span className="period-now-label">по наст. время</span>
        ) : (
          <PeriodSelects m={p.em} y={p.ey} onM={(v) => set({ em: v })} onY={(v) => set({ ey: v })} />
        )}
      </div>
      <label className="period-check">
        <input
          type="checkbox"
          checked={p.present}
          onChange={(e) => set({ present: e.target.checked, em: '', ey: '' })}
        />
        по наст. время
      </label>
    </div>
  );
}

function ExperienceCard({ items, onChange }: { items: ExpItem[]; onChange: (next: ExpItem[]) => void }) {
  function add() {
    onChange([...items, { id: uid(), title: '', company: '', period: '', location: '', description: '' }]);
  }
  function patch(id: string, key: keyof ExpItem, val: string) {
    onChange(items.map((e) => (e.id === id ? { ...e, [key]: val } : e)));
  }
  return (
    <div className="card ed-card">
      <h2>
        <Svg>{I.case}</Svg>Опыт работы<span className="sp" />
        <span className="add" onClick={add}><Svg w={13}>{I.plus}</Svg>Добавить</span>
      </h2>
      {items.length === 0 && (
        <div style={{ color: 'var(--muted)', fontSize: 13.5 }}>
          Добавьте места работы - они формируют резюме и влияют на ATS-оценку.
        </div>
      )}
      {items.map((e) => (
        <div className="exp-item" key={e.id}>
          <div className="exp-head">
            <b style={{ fontSize: 14, flex: 1 }}>{e.title || e.company || 'Новый опыт'}</b>
            <span className="del" onClick={() => onChange(items.filter((x) => x.id !== e.id))} style={{ cursor: 'pointer', color: 'var(--faint)' }}>
              <Svg w={15}>{I.trash}</Svg>
            </span>
          </div>
          <div className="form-grid2">
            <div className="input-wrap"><label className="input-label">Должность</label><input className="input" value={e.title} onChange={(ev) => patch(e.id, 'title', ev.target.value)} placeholder="Backend-разработчик" /></div>
            <div className="input-wrap"><label className="input-label">Компания</label><input className="input" value={e.company} onChange={(ev) => patch(e.id, 'company', ev.target.value)} placeholder="Компания" /></div>
          </div>
          <PeriodPicker value={e.period} onChange={(v) => patch(e.id, 'period', v)} />
          <div className="input-wrap"><label className="input-label">Локация</label><input className="input" value={e.location} onChange={(ev) => patch(e.id, 'location', ev.target.value)} placeholder="Москва / Удалённо" /></div>
          <div className="input-wrap">
            <label className="input-label">Описание</label>
            <textarea className="input" rows={2} value={e.description} onChange={(ev) => patch(e.id, 'description', ev.target.value)} placeholder="Чем занимались, измеримые результаты..." style={{ resize: 'vertical', fontFamily: 'inherit' }} />
          </div>
        </div>
      ))}
    </div>
  );
}

function EducationCard({ items, onChange }: { items: EduItem[]; onChange: (next: EduItem[]) => void }) {
  function add() {
    onChange([...items, { id: uid(), school: '', degree: '', period: '' }]);
  }
  function patch(id: string, key: keyof EduItem, val: string) {
    onChange(items.map((e) => (e.id === id ? { ...e, [key]: val } : e)));
  }
  return (
    <div className="card ed-card">
      <h2>
        <Svg>{I.cap}</Svg>Образование<span className="sp" />
        <span className="add" onClick={add}><Svg w={13}>{I.plus}</Svg>Добавить</span>
      </h2>
      {items.length === 0 && (
        <div style={{ color: 'var(--muted)', fontSize: 13.5 }}>
          Парсеры вакансий ищут раздел образования - добавьте хотя бы одну запись.
        </div>
      )}
      {items.map((e) => (
        <div className="exp-item" key={e.id}>
          <div className="exp-head">
            <b style={{ fontSize: 14, flex: 1 }}>{e.school || 'Учебное заведение'}</b>
            <span className="del" onClick={() => onChange(items.filter((x) => x.id !== e.id))} style={{ cursor: 'pointer', color: 'var(--faint)' }}>
              <Svg w={15}>{I.trash}</Svg>
            </span>
          </div>
          <div className="form-grid2">
            <div className="input-wrap"><label className="input-label">Учебное заведение</label><input className="input" value={e.school} onChange={(ev) => patch(e.id, 'school', ev.target.value)} placeholder="МГУ" /></div>
            <div className="input-wrap"><label className="input-label">Специальность</label><input className="input" value={e.degree} onChange={(ev) => patch(e.id, 'degree', ev.target.value)} placeholder="Прикладная математика" /></div>
          </div>
          <div className="input-wrap"><label className="input-label">Период</label><input className="input" value={e.period} onChange={(ev) => patch(e.id, 'period', ev.target.value)} placeholder="2016 - 2020" /></div>
        </div>
      ))}
    </div>
  );
}

// ─── AI analysis block ────────────────────────────────────────────────────────

interface Analysis {
  model: string;
  strengths: string[];
  improvements: string[];
  raw: Record<string, unknown>;
}

// Normalise the analyze endpoint's free-form `fields` into strengths/improvements.
function normalizeAnalysis(model: string, fields: Record<string, unknown>): Analysis {
  const pick = (...keys: string[]): string[] => {
    for (const k of Object.keys(fields)) {
      if (keys.some((kk) => k.toLowerCase().includes(kk))) {
        const v = fields[k];
        if (Array.isArray(v)) return v.map(String);
        if (typeof v === 'string') return v.split(/\n|;|·/).map((s) => s.trim()).filter(Boolean);
      }
    }
    return [];
  };
  return {
    model,
    strengths: pick('strength', 'сильн', 'pros', 'good'),
    improvements: pick('improv', 'улучш', 'weak', 'cons', 'gap'),
    raw: fields,
  };
}

function AiBlock({ analysis, onClose }: { analysis: Analysis; onClose: () => void }) {
  const hasCols = analysis.strengths.length > 0 || analysis.improvements.length > 0;
  return (
    <div className="ai-block">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <span className="ai-tag"><span className="sp"><Svg w={11}>{I.bolt}</Svg></span>AI-разбор резюме ({analysis.model})</span>
        <button className="btn btn-ghost btn-sm" onClick={onClose}><Svg w={14}>{I.x}</Svg></button>
      </div>
      {hasCols ? (
        <div className="ai-cols">
          <div className="ai-col good">
            <h4><Svg w={15}>{I.check}</Svg>Сильные стороны</h4>
            <ul>{analysis.strengths.map((s, i) => <li key={i}>{s}</li>)}</ul>
          </div>
          <div className="ai-col bad">
            <h4><Svg w={15}>{I.warn}</Svg>Что улучшить</h4>
            <ul>{analysis.improvements.map((s, i) => <li key={i}>{s}</li>)}</ul>
          </div>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8, fontSize: 13 }}>
          {Object.entries(analysis.raw).map(([k, v]) => (
            <div key={k}><b style={{ textTransform: 'capitalize' }}>{k}:</b> <span style={{ color: 'var(--muted)' }}>{typeof v === 'string' ? v : JSON.stringify(v)}</span></div>
          ))}
        </div>
      )}
    </div>
  );
}

// ─── Paper preview ────────────────────────────────────────────────────────────

function Paper({ m, ats }: { m: ResumeMeta; ats: boolean }) {
  const c = m.contacts;
  const accent = ats ? '#1a1d27' : m.accent;
  return (
    <div className={`paper${ats ? ' ats' : ''}`} id="resume-paper">
      <div className="pname">{c.name || 'Ваше имя'}</div>
      <div className="prole" style={ats ? undefined : { color: accent }}>{c.role || 'Должность'}</div>
      <div className="pcontacts">
        {[c.email, c.phone, c.location, c.github].filter(Boolean).map((x, i) => <span key={i}>{x}</span>)}
      </div>
      {m.skills.length > 0 && (
        <div className="psec">
          <div className="ph">Навыки</div>
          <div className="pskills">{m.skills.map((s) => <span className="pskill" key={s} style={ats ? undefined : { background: hexSoft(accent), color: accent }}>{s}</span>)}</div>
        </div>
      )}
      {m.experience.length > 0 && (
        <div className="psec">
          <div className="ph">Опыт работы</div>
          {m.experience.map((e) => (
            <div className="pexp" key={e.id}>
              <div className="pt">{[e.title, e.company].filter(Boolean).join(' · ')}</div>
              <div className="pm"><span>{e.location}</span><span>{e.period}</span></div>
              {e.description && <div className="pd">{e.description}</div>}
            </div>
          ))}
        </div>
      )}
      {m.education.length > 0 && (
        <div className="psec">
          <div className="ph">Образование</div>
          {m.education.map((e) => (
            <div className="pexp" key={e.id}>
              <div className="pt">{[e.degree, e.school].filter(Boolean).join(' · ')}</div>
              <div className="pm"><span /><span>{e.period}</span></div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function hexSoft(hex: string): string {
  // #rrggbb -> rgba with 0.12 alpha for soft skill chips in the preview
  const h = hex.replace('#', '');
  if (h.length !== 6) return 'rgba(47,107,255,0.12)';
  const r = parseInt(h.slice(0, 2), 16);
  const g = parseInt(h.slice(2, 4), 16);
  const b = parseInt(h.slice(4, 6), 16);
  return `rgba(${r},${g},${b},0.12)`;
}

// ─── Save-state badge ─────────────────────────────────────────────────────────

type SaveState = 'idle' | 'saving' | 'saved';

function SaveBadge({ state }: { state: SaveState }) {
  if (state === 'idle') return null;
  const label = state === 'saving' ? 'Сохранение...' : 'Сохранено';
  const color = state === 'saving' ? 'var(--muted)' : 'var(--ok)';
  return <span style={{ fontSize: 12.5, color, fontFamily: "'Geist Mono', monospace" }}>{label}</span>;
}

// ─── Builder (active resume) ──────────────────────────────────────────────────

// ─── Platform sync (pull/import/push across job platforms) ────────────────────

function PlatformsPanel({ resumeId, linkedHash, onImported }: { resumeId: string; linkedHash: string | null; onImported: (r: Resume) => void }) {
  const { data: platforms } = useResumePlatforms();
  const pull = usePullPlatform();
  const importPlatform = useImportPlatform();
  const push = usePushPlatform();
  const [openName, setOpenName] = useState<string | null>(null);
  const [pulled, setPulled] = useState<PlatformResumeView | null>(null);
  const [selectedHash, setSelectedHash] = useState<string>('');
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const list = platforms ?? [];
  // The resumes the opened platform hosts (hh.ru may have several) - a picker.
  const { data: platformResumes } = usePlatformResumes(openName);

  async function pullHash(name: string, hash?: string) {
    setErr(''); setPulled(null);
    try {
      const r = await pull.mutateAsync({ name, resumeHash: hash });
      if (r) { setPulled(r); if (r.hash) setSelectedHash(r.hash); }
    } catch { setErr('Не удалось получить резюме с платформы. Проверьте подключение сессии.'); }
  }
  async function handlePull(name: string) {
    setMsg(''); setSelectedHash(''); setOpenName(name);
    await pullHash(name);
  }
  async function handleSelect(name: string, hash: string) {
    setSelectedHash(hash);
    setMsg('');
    await pullHash(name, hash);
  }
  async function handleImport(name: string) {
    setErr(''); setMsg('');
    try {
      const r = await importPlatform.mutateAsync({ name, resumeId, resumeHash: selectedHash || undefined });
      if (r) { onImported(r); setMsg('Резюме импортировано в ваше каноническое резюме.'); }
    } catch { setErr('Не удалось импортировать.'); }
  }
  async function handlePush(name: string, label: string, resumeHash?: string) {
    setErr(''); setMsg('');
    const confirmText = resumeHash
      ? `Обновить существующее резюме на ${label} вашим каноническим? Поля резюме на площадке будут перезаписаны.`
      : `Выгрузить ваше резюме на ${label}? Будет создан новый черновик на площадке.`;
    if (!window.confirm(confirmText)) return;
    try {
      const r = await push.mutateAsync({ name, resumeId, resumeHash });
      setMsg(r?.detail ?? 'Готово.');
    } catch { setErr('Не удалось выгрузить на платформу.'); }
  }

  if (list.length === 0) return null;

  return (
    <div className="card ed-card">
      <h2><Svg>{I.grid}</Svg>Резюме на платформах</h2>
      <p style={{ color: 'var(--muted)', fontSize: 13.5, marginBottom: 10 }}>
        Ваше каноническое резюме здесь — источник правды для откликов и ИИ. Подтяните
        резюме с площадки, чтобы заполнить его, или выгрузите обратно.
      </p>
      <div style={{
        marginBottom: 14, padding: '8px 11px', borderRadius: 8, fontSize: 12.5,
        border: '1px solid var(--line)',
        background: linkedHash ? 'rgba(34,197,94,0.08)' : 'rgba(148,163,184,0.08)',
      }}>
        {linkedHash ? (
          <>🔗 <b>Привязано к hh-резюме</b> <code style={{ fontSize: 11 }}>{linkedHash.slice(0, 10)}…</code>.
            Автопилот откликается этим hh-резюме. Разные резюме = разные кандидаты.</>
        ) : (
          <>⚠️ <b>Не привязано к hh-резюме.</b> Отклики пойдут hh-резюме по умолчанию (из настроек сессии),
            а не как отдельный кандидат. Чтобы привязать — нажмите <b>«Показать»</b> → выберите нужное
            hh-резюме → <b>«Импортировать в моё резюме»</b> (или <b>«Выгрузить»</b>).</>
        )}
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        {list.map((p) => (
          <div key={p.name} style={{ border: '1px solid var(--line)', borderRadius: 10, padding: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <span style={{ fontWeight: 600, fontSize: 14 }}>{p.label}</span>
              <span className={`badge ${p.connected ? 'badge-green' : 'badge-faint'}`} style={{ fontSize: 11 }}>
                {p.connected ? 'подключено' : 'не подключено'}
              </span>
              <span style={{ flex: 1 }} />
              {p.connected && p.can_read && (
                <button className="btn btn-secondary btn-sm" onClick={() => handlePull(p.name)} disabled={pull.isPending}>
                  {pull.isPending && openName === p.name ? 'Загрузка...' : 'Показать'}
                </button>
              )}
              {p.connected && p.can_write && (
                <button className="btn btn-ghost btn-sm" onClick={() => handlePush(p.name, p.label)} disabled={push.isPending}>
                  Выгрузить
                </button>
              )}
            </div>
            {!p.connected && (
              <div style={{ fontSize: 12, color: 'var(--muted)', marginTop: 6 }}>
                Подключите сессию в разделе «{p.label} (веб-сессия)».
              </div>
            )}
            {openName === p.name && (platformResumes?.length ?? 0) > 1 && (
              <div style={{ marginTop: 10, display: 'flex', alignItems: 'center', gap: 8 }}>
                <span style={{ fontSize: 12.5, color: 'var(--muted)' }}>Резюме на площадке:</span>
                <select
                  className="input"
                  style={{ width: 'auto', minWidth: 200, flex: 1 }}
                  value={selectedHash}
                  onChange={(e) => void handleSelect(p.name, e.target.value)}
                  disabled={pull.isPending}
                >
                  {(platformResumes ?? []).map((r) => (
                    <option key={r.hash} value={r.hash}>{r.title}</option>
                  ))}
                </select>
              </div>
            )}
            {openName === p.name && pulled && (
              <div style={{ marginTop: 10, borderTop: '1px solid var(--line)', paddingTop: 10 }}>
                <div style={{ fontWeight: 600, fontSize: 13 }}>{pulled.title}</div>
                <div style={{ fontSize: 12, color: 'var(--muted)', margin: '2px 0 8px' }}>
                  Опыт: ~{pulled.experience_years} лет · Навыков: {pulled.skills.length}
                </div>
                {pulled.skills.length > 0 && (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, marginBottom: 8 }}>
                    {pulled.skills.slice(0, 12).map((s) => (
                      <span key={s} className="chip" style={{ fontSize: 11 }}>{s}</span>
                    ))}
                  </div>
                )}
                {pulled.experience.slice(0, 3).map((e, i) => (
                  <div key={i} style={{ fontSize: 12.5, marginBottom: 4 }}>
                    <b>{[e.title, e.company].filter(Boolean).join(' / ')}</b>
                    {e.period ? <span style={{ color: 'var(--muted)' }}> ({e.period})</span> : null}
                  </div>
                ))}
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginTop: 8 }}>
                  <button className="btn btn-primary btn-sm" onClick={() => handleImport(p.name)} disabled={importPlatform.isPending}>
                    {importPlatform.isPending ? 'Импортирую...' : 'Импортировать в моё резюме'}
                  </button>
                  {p.can_write && pulled.hash && (
                    <button className="btn btn-secondary btn-sm" onClick={() => handlePush(p.name, p.label, pulled.hash ?? undefined)} disabled={push.isPending}>
                      {push.isPending ? 'Обновляю...' : 'Обновить это резюме каноническим'}
                    </button>
                  )}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
      {msg && <div style={{ marginTop: 12, fontSize: 13, color: 'var(--ok)' }}>{msg}</div>}
      {err && <div style={{ marginTop: 12, fontSize: 13, color: 'var(--danger)' }}>{err}</div>}
    </div>
  );
}

function Builder({ resume, fallback }: { resume: Resume; fallback: { name?: string; email?: string } }) {
  const updateResume = useUpdateResume();
  const analyzeResume = useAnalyzeResume();
  const authorResume = useAuthorResume();
  const { isMobile } = useDevice();

  const [title, setTitle] = useState(resume.title);
  const [meta, setMeta] = useState<ResumeMeta>(() => readMeta(resume, fallback));
  const [mode, setMode] = useState<'pretty' | 'ats'>('pretty');
  const [saveState, setSaveState] = useState<SaveState>('idle');
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [analyzeError, setAnalyzeError] = useState('');
  const [mobileTab, setMobileTab] = useState<'editor' | 'preview'>('editor');
  const [authorText, setAuthorText] = useState('');
  const [authorErr, setAuthorErr] = useState('');

  // Reset local state when switching to a different resume.
  useEffect(() => {
    setTitle(resume.title);
    setMeta(readMeta(resume, fallback));
    setAnalysis(null);
    setAnalyzeError('');
    setSaveState('idle');
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [resume.id]);

  const ats = useMemo(() => computeAts(meta), [meta]);

  // Debounced autosave. useCallbackRef keeps the latest values without
  // re-arming the timer dependency.
  const save = useCallbackRef(async (nextTitle: string, nextMeta: ResumeMeta) => {
    setSaveState('saving');
    try {
      await updateResume.mutateAsync({
        id: resume.id,
        data: { title: nextTitle, meta: nextMeta as unknown as Record<string, unknown>, raw_text: metaToRawText(nextTitle, nextMeta) },
      });
      setSaveState('saved');
    } catch {
      setSaveState('idle');
    }
  });

  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const dirty = useRef(false);
  function schedule(nextTitle: string, nextMeta: ResumeMeta) {
    dirty.current = true;
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => { void save(nextTitle, nextMeta); }, 700);
  }
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);

  function updateMeta(next: ResumeMeta) {
    setMeta(next);
    schedule(title, next);
  }
  function updateTitle(next: string) {
    setTitle(next);
    schedule(next, meta);
  }

  async function handleAnalyze() {
    setAnalyzeError('');
    setAnalysis(null);
    // Make sure the latest text is persisted before the model reads raw_text.
    if (dirty.current) {
      if (timer.current) clearTimeout(timer.current);
      await save(title, meta);
      dirty.current = false;
    }
    try {
      const res = await analyzeResume.mutateAsync(resume.id);
      if (res) setAnalysis(normalizeAnalysis(res.model, res.fields));
    } catch (err: unknown) {
      const status = (err as { response?: { status?: number } })?.response?.status;
      if (status === 402) setAnalyzeError('Нужен AI-ключ. Добавьте LLM-провайдер в разделе «Источники».');
      else if (status === 400) setAnalyzeError('Заполните резюме - модели нечего анализировать.');
      else setAnalyzeError('Ошибка анализа. Попробуйте ещё раз.');
    }
  }

  async function handleAuthor() {
    setAuthorErr('');
    if (authorText.trim().length < 20) { setAuthorErr('Опишите опыт подробнее (минимум 20 символов).'); return; }
    try {
      const updated = await authorResume.mutateAsync({ free_text: authorText.trim(), resume_id: resume.id });
      if (updated) {
        // Hydrate the builder from the AI-built resume (same id, so the reset
        // effect won't fire) and mark it saved.
        setTitle(updated.title);
        setMeta(readMeta(updated, fallback));
        setSaveState('saved');
        setAuthorText('');
      }
    } catch (err: unknown) {
      const status = (err as { response?: { status?: number } })?.response?.status;
      if (status === 400 || status === 402) setAuthorErr('Нужен AI-ключ. Добавьте LLM-провайдер в разделе «Источники».');
      else setAuthorErr('Не удалось собрать резюме. Попробуйте ещё раз.');
    }
  }

  function handleUpload(file: File) {
    const reader = new FileReader();
    reader.onload = () => {
      const text = String(reader.result ?? '').slice(0, 20000);
      const next = { ...meta };
      // Seed raw text into the first experience description bucket is wrong;
      // instead keep raw text available to the AI via raw_text. We map the file
      // text into a note experience only if the resume is otherwise empty.
      updateResume.mutateAsync({ id: resume.id, data: { raw_text: text } }).then(() => setSaveState('saved')).catch(() => {});
      // Best-effort: pull an email / phone out of the text into contacts.
      const email = text.match(/[\w.+-]+@[\w-]+\.[\w.-]+/)?.[0];
      const phone = text.match(/\+\d[\d\s()-]{7,}/)?.[0];
      if (email && !next.contacts.email) next.contacts.email = email;
      if (phone && !next.contacts.phone) next.contacts.phone = phone.trim();
      updateMeta(next);
    };
    reader.readAsText(file);
  }

  return (
    <>
      <PageHeader
        crumb="Профиль"
        title="Резюме"
        sub={`${title}`}
        actions={<SaveBadge state={saveState} />}
      />

      {/* Mobile tab switcher */}
      {isMobile && (
        <div className="rz-tabs">
          <button className={mobileTab === 'editor' ? 'act' : ''} onClick={() => setMobileTab('editor')}>
            <Svg w={14}>{I.doc}</Svg> Редактор
          </button>
          <button className={mobileTab === 'preview' ? 'act' : ''} onClick={() => setMobileTab('preview')}>
            <Svg w={14}>{I.grid}</Svg> Превью
          </button>
        </div>
      )}

      <div className="rz-layout">
        {/* EDITOR */}
        <div className="editor" style={{ display: (!isMobile || mobileTab === 'editor') ? 'flex' : 'none', flexDirection: 'column', gap: 18 }}>
          <div className="input-wrap">
            <label className="input-label">Название резюме</label>
            <input className="input" value={title} onChange={(e) => updateTitle(e.target.value)} placeholder="напр. Backend Engineer" />
          </div>

          <div className="card ed-card">
            <h2><Svg>{I.bolt}</Svg>Собрать резюме из текста (ИИ)</h2>
            <p style={{ color: 'var(--muted)', fontSize: 13.5, marginBottom: 12 }}>
              Опишите свой опыт максимально подробно — свободным текстом. ИИ разложит
              его по разделам (навыки, опыт, образование), а вы поправите. Нужен LLM-провайдер.
            </p>
            <textarea
              className="input"
              style={{ minHeight: 120, resize: 'vertical', fontFamily: 'inherit' }}
              placeholder="Напр.: Python-разработчик, 5 лет. Работал в Acme (2019–2024): бэкенд на FastAPI и PostgreSQL, сервисы под нагрузкой, Celery. Образование: МГУ, ВМК. Навыки: Python, FastAPI, Docker..."
              value={authorText}
              onChange={(e) => setAuthorText(e.target.value)}
            />
            <button
              className="btn btn-primary"
              style={{ marginTop: 12 }}
              onClick={handleAuthor}
              disabled={authorResume.isPending}
            >
              <Svg w={15}>{I.bolt}</Svg>{authorResume.isPending ? 'Собираю...' : 'Собрать резюме ИИ'}
            </button>
            {authorErr && <div style={{ marginTop: 12, fontSize: 13, color: 'var(--danger)' }}>{authorErr}</div>}
          </div>

          <PlatformsPanel
            resumeId={resume.id}
            linkedHash={
              ((resume.meta as Record<string, { hh_web?: { hash?: string } }> | undefined)
                ?.platform_sync?.hh_web?.hash) ?? null
            }
            onImported={(updated) => {
              setTitle(updated.title);
              setMeta(readMeta(updated, fallback));
              setSaveState('saved');
            }}
          />

          <label className="upload">
            <input type="file" accept=".txt,.md,.json" style={{ display: 'none' }} onChange={(e) => { const f = e.target.files?.[0]; if (f) handleUpload(f); e.target.value = ''; }} />
            <span className="uic"><Svg w={22}>{I.up}</Svg></span>
            <div style={{ flex: 1 }}>
              <div className="ut">Загрузить текст резюме (.txt / .md)</div>
              <div className="uh">Достанем контакты и текст для AI-анализа · до 20 КБ</div>
            </div>
            <span className="btn btn-secondary btn-sm">Выбрать файл</span>
          </label>

          <ContactsCard c={meta.contacts} onChange={(c) => updateMeta({ ...meta, contacts: c })} />
          <SkillsCard skills={meta.skills} role={meta.contacts.role} onChange={(s) => updateMeta({ ...meta, skills: s })} />
          <ExperienceCard items={meta.experience} onChange={(x) => updateMeta({ ...meta, experience: x })} />
          <EducationCard items={meta.education} onChange={(x) => updateMeta({ ...meta, education: x })} />

          <div className="card ed-card">
            <h2><Svg>{I.bolt}</Svg>AI-разбор</h2>
            <p style={{ color: 'var(--muted)', fontSize: 13.5, marginBottom: 14 }}>
              Модель оценит резюме и подскажет, что усилить. Нужен подключённый LLM-провайдер.
            </p>
            <button className="btn btn-primary" onClick={handleAnalyze} disabled={analyzeResume.isPending}>
              <Svg w={15}>{I.bolt}</Svg>{analyzeResume.isPending ? 'Анализирую...' : 'Запустить AI-анализ'}
            </button>
            {analyzeError && <div style={{ marginTop: 12, fontSize: 13, color: 'var(--danger)' }}>{analyzeError}</div>}
            {analysis && <div style={{ marginTop: 14 }}><AiBlock analysis={analysis} onClose={() => setAnalysis(null)} /></div>}
          </div>
        </div>

        {/* PREVIEW + TEMPLATES + ATS */}
        <aside className="preview-col" style={{ display: (!isMobile || mobileTab === 'preview') ? 'flex' : 'none' }}>
          <div className="card prev-toolbar">
            <div className="mode-seg">
              <button className={mode === 'pretty' ? 'act' : ''} onClick={() => setMode('pretty')}><Svg w={13}>{I.smile}</Svg>Красивое</button>
              <button className={mode === 'ats' ? 'act' : ''} onClick={() => setMode('ats')}><Svg w={13}>{I.grid}</Svg>Под ATS</button>
            </div>
            <span style={{ flex: 1 }} />
            <button className="btn btn-primary btn-sm" onClick={() => window.print()}><Svg w={14}>{I.download}</Svg>Скачать PDF</button>
          </div>

          <Paper m={meta} ats={mode === 'ats'} />

          <div className="card ed-card">
            <h2 style={{ marginBottom: 12 }}><Svg>{I.grid}</Svg>Шаблон</h2>
            <div className="tpl-gal">
              <div className={`tpl-opt${meta.template === 'minimal' ? ' act' : ''}`} onClick={() => updateMeta({ ...meta, template: 'minimal' })}>
                <div className="tprev"><div className="b lg" /><div className="b sm" /><div className="b" /><div className="b sm" /></div>
                <div className="tnm">Минимал</div>
              </div>
              <div className={`tpl-opt t2${meta.template === 'sidebar' ? ' act' : ''}`} onClick={() => updateMeta({ ...meta, template: 'sidebar' })}>
                <div className="tprev"><div className="side" /><div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 3 }}><div className="b lg" /><div className="b" /><div className="b sm" /></div></div>
                <div className="tnm">Сайдбар</div>
              </div>
              <div className={`tpl-opt${meta.template === 'center' ? ' act' : ''}`} onClick={() => updateMeta({ ...meta, template: 'center' })}>
                <div className="tprev" style={{ alignItems: 'center' }}><div className="b lg" style={{ margin: '0 auto' }} /><div className="b sm" style={{ margin: '0 auto' }} /><div className="b" /></div>
                <div className="tnm">Центр</div>
              </div>
            </div>
            <div className="theme-dots">
              {ACCENTS.map((a) => (
                <span key={a} className={`tdot${meta.accent === a ? ' act' : ''}`} style={{ background: a }} onClick={() => updateMeta({ ...meta, accent: a })} />
              ))}
            </div>
          </div>

          <div className="card">
            <div className="ats-score">
              <svg className="ats-ring" width="72" height="72" viewBox="0 0 72 72">
                <circle cx="36" cy="36" r="30" fill="none" stroke="var(--surface2)" strokeWidth="8" />
                <circle
                  cx="36" cy="36" r="30" fill="none"
                  stroke={ats.score >= 80 ? 'var(--ok)' : 'var(--warn)'}
                  strokeWidth="8" strokeLinecap="round"
                  strokeDasharray="188.5"
                  strokeDashoffset={188.5 * (1 - ats.score / 100)}
                  transform="rotate(-90 36 36)"
                />
                <text x="36" y="40" textAnchor="middle" fontFamily="Geist" fontSize="19" fontWeight="600" fill="var(--ink)">{ats.score}</text>
              </svg>
              <div className="ats-info">
                <div className="at">ATS-совместимость: {ats.score}/100</div>
                <div className="ad">{ats.score >= 80 ? 'Отлично парсится' : 'Парсится, но есть что подтянуть'}</div>
              </div>
            </div>
            <div className="ats-issues">
              {ats.issues.map((iss, i) => (
                <div className={`ats-issue ${iss.ok ? 'ok' : 'warn'}`} key={i}>
                  <span className="ii"><Svg w={11}>{iss.ok ? I.check : I.warn}</Svg></span>
                  {iss.text}
                </div>
              ))}
            </div>
          </div>
        </aside>
      </div>
    </>
  );
}

// ─── Empty state ──────────────────────────────────────────────────────────────

function EmptyState({ onAdd, busy }: { onAdd: () => void; busy: boolean }) {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 16, padding: '72px 24px', textAlign: 'center' }}>
      <span style={{ width: 48, height: 48, color: 'var(--faint)' }}><Svg w={48}>{I.doc}</Svg></span>
      <div>
        <div style={{ fontWeight: 600, fontSize: 16, marginBottom: 6 }}>Пока нет резюме</div>
        <div style={{ color: 'var(--muted)', fontSize: 14 }}>Создайте резюме - заполните контакты, навыки и опыт, а превью соберётся само.</div>
      </div>
      <button className="btn btn-primary" onClick={onAdd} disabled={busy}>
        <Svg w={16}>{I.plus}</Svg>{busy ? 'Создание...' : 'Создать резюме'}
      </button>
    </div>
  );
}

// ─── Root ─────────────────────────────────────────────────────────────────────

export function ResumesPage() {
  const { user } = useAuth();
  const { data: resumes, isLoading } = useResumes();
  const createResume = useCreateResume();
  const deleteResume = useDeleteResume();
  const [activeId, setActiveId] = useState<string | null>(null);

  const list = resumes ?? [];
  const active = list.find((r) => r.id === activeId) ?? list.find((r) => r.is_default) ?? list[0] ?? null;

  const fallback = { name: user?.displayName ?? undefined, email: user?.email };

  async function handleCreate() {
    const title = 'Новое резюме';
    const meta = emptyMeta(fallback);
    const created = await createResume.mutateAsync({
      title,
      source_kind: 'text',
      // Backend rule: a text resume must carry non-empty raw_text. Seed it from
      // the (possibly empty) structured meta, which falls back to the title.
      raw_text: metaToRawText(title, meta),
      meta: meta as unknown as Record<string, unknown>,
      is_default: list.length === 0,
    });
    if (created) setActiveId(created.id);
  }

  async function handleDelete() {
    if (!active) return;
    await deleteResume.mutateAsync(active.id);
    setActiveId(null);
  }

  if (isLoading) {
    return (
      <>
        <PageHeader crumb="Профиль" title="Резюме" />
        <div className="rz-layout">
          <div className="card ed-card" style={{ height: 320 }} />
          <div className="card" style={{ height: 480 }} />
        </div>
      </>
    );
  }

  if (!active) {
    return (
      <>
        <PageHeader crumb="Профиль" title="Резюме" />
        <EmptyState onAdd={handleCreate} busy={createResume.isPending} />
      </>
    );
  }

  return (
    <>
      {/* Resume switcher + actions bar */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 4, flexWrap: 'wrap' }}>
        <select
          className="input"
          style={{ width: 'auto', minWidth: 200 }}
          value={active.id}
          onChange={(e) => {
            if (e.target.value === '__new') { void handleCreate(); return; }
            setActiveId(e.target.value);
          }}
        >
          {list.map((r) => <option key={r.id} value={r.id}>{r.title}{r.is_default ? ' · основное' : ''}</option>)}
          <option value="__new">+ Новое резюме</option>
        </select>
        <span style={{ flex: 1 }} />
        <button className="btn btn-ghost btn-sm" onClick={handleDelete} disabled={deleteResume.isPending} style={{ color: 'var(--danger)' }}>
          <Svg w={15}>{I.trash}</Svg>Удалить
        </button>
      </div>

      <Builder key={active.id} resume={active} fallback={fallback} />
    </>
  );
}
