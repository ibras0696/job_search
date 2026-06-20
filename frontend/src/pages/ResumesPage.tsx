import { useState } from 'react';
import { PageHeader } from '@/components/PageHeader';
import { Card, Skeleton, Toggle } from '@/components/ui';
import { useResumes, useAnalyzeResume, useExportPdf } from '@/lib/hooks/useResumes';

// ResumesPage - 1:1 with design/app/resumes.html (TZ §22).
// Data loaded from GET /api/v1/resumes; analyze via POST /api/v1/resumes/{id}/analyze.
// ATS check via POST /api/v1/resumes/{id}/ats-check.

// ─── MOCK-MOCK: resume editor state until real parse + PATCH endpoints are wired ─
const MOCK_MOCK_contacts = {
  name: 'Ибрагим Алиев',
  role: 'Backend Engineer',
  email: 'davea5201@zohomail.com',
  phone: '+7 (905) 471-22-08',
};

// MOCK-MOCK: skills list - replace with parsed.skills from GET /api/v1/resumes/{id}
const MOCK_MOCK_skills_init = ['Python', 'FastAPI', 'PostgreSQL', 'Celery', 'Docker', 'Redis'];

// MOCK-MOCK: experience list - replace with parsed.experience from GET /api/v1/resumes/{id}
const MOCK_MOCK_experience = [
  {
    id: 'exp1',
    title: 'Backend Engineer',
    company: 'Тинькофф',
    period: '2022 - наст. время',
    location: 'Москва',
    description: 'Микросервисы на FastAPI, async-обработка, нагрузка 5k RPS. Снизил латентность p99 на 40%.',
  },
  {
    id: 'exp2',
    title: 'Python Developer',
    company: 'Стартап',
    period: '2020 - 2022',
    location: 'Удаленно',
    description: '',
  },
];

// MOCK-MOCK: AI analysis - replace with POST /api/v1/resumes/{id}/analyze response
const MOCK_MOCK_ai_analysis = {
  strengths: [
    'Измеримые результаты (p99 -40%, 5k RPS)',
    'Четкий бэкенд-стек без воды',
    'Прогрессия грейда видна',
  ],
  improvements: [
    'Нет раздела "Образование"',
    'Добавьте ссылку на GitHub',
    'Второй опыт без описания',
  ],
};

// MOCK-MOCK: ATS check result - replace with POST /api/v1/resumes/{id}/ats-check response
const MOCK_MOCK_ats = {
  score: 74,
  issues: [
    { severity: 'ok' as const, text: 'Одноколоночная структура - ATS прочитает' },
    { severity: 'ok' as const, text: 'Стандартные заголовки секций' },
    { severity: 'warn' as const, text: 'Добавьте раздел "Образование" - его ищут парсеры' },
    { severity: 'warn' as const, text: 'Телефон в формате +7 без скобок парсится надежнее' },
  ],
};

// MOCK-MOCK: templates - replace with GET /api/v1/resumes/templates
const MOCK_MOCK_templates = [
  { id: 'minimal', name: 'Минимал', variant: '' },
  { id: 'sidebar', name: 'Сайдбар', variant: 't2' },
  { id: 'center', name: 'Центр', variant: 'center' },
];

const MOCK_MOCK_theme_colors = ['#2f6bff', '#16b364', '#d97757', '#7c3aed', '#0f172a'];

// ─── Icon components (Phosphor-style inline SVG, no hand-rolled logos) ──────────

function IconUpload() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 16V4M7 9l5-5 5 5" />
      <path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2" />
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

function IconStar() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round">
      <path d="M12 2l3 7h7l-5.5 4 2 7L12 16l-6.5 4 2-7L2 9h7l3-7Z" />
    </svg>
  );
}

function IconBriefcase() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <rect x="3" y="7" width="18" height="13" rx="2" />
      <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
    </svg>
  );
}

function IconPlus() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <path d="M12 5v14M5 12h14" />
    </svg>
  );
}

function IconTrash() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6" />
    </svg>
  );
}

function IconGrip() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
      <circle cx="9" cy="6" r="1" fill="currentColor" /><circle cx="9" cy="12" r="1" fill="currentColor" />
      <circle cx="9" cy="18" r="1" fill="currentColor" /><circle cx="15" cy="6" r="1" fill="currentColor" />
      <circle cx="15" cy="12" r="1" fill="currentColor" /><circle cx="15" cy="18" r="1" fill="currentColor" />
    </svg>
  );
}

function IconX() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
      <path d="M6 6l12 12M18 6L6 18" />
    </svg>
  );
}

function IconSmile() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <circle cx="12" cy="12" r="9" />
      <path d="M8 14s1.5 2 4 2 4-2 4-2M9 9h.01M15 9h.01" />
    </svg>
  );
}

function IconDoc() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <path d="M4 4h16v16H4z" />
      <path d="M8 9h8M8 13h8M8 17h5" />
    </svg>
  );
}

function IconLayout() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <rect x="3" y="3" width="7" height="18" rx="1" />
      <rect x="13" y="3" width="8" height="9" rx="1" />
      <rect x="13" y="15" width="8" height="6" rx="1" />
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

function IconCheck() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M5 12l5 5L20 7" />
    </svg>
  );
}

function IconWarn() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <path d="M12 9v6M12 18h.01" />
    </svg>
  );
}

function IconDownload() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M12 3v12M8 11l4 4 4-4" />
      <path d="M4 19h16" />
    </svg>
  );
}

// ─── Skills editor section ────────────────────────────────────────────────────

function SkillsEditor({
  skills,
  onRemove,
}: {
  skills: string[];
  onRemove: (skill: string) => void;
}) {
  return (
    <div className="skill-edit">
      {skills.map((s) => (
        <span key={s} className="skill-tag">
          {s}
          <span className="x" onClick={() => onRemove(s)} role="button" aria-label={`Удалить ${s}`}>
            <IconX />
          </span>
        </span>
      ))}
      <button className="skill-add">+ навык</button>
    </div>
  );
}

// ─── Experience editor section ────────────────────────────────────────────────

interface ExpItem {
  id: string;
  title: string;
  company: string;
  period: string;
  location: string;
  description: string;
}

function ExperienceEditor({
  items,
  onRemove,
}: {
  items: ExpItem[];
  onRemove: (id: string) => void;
}) {
  return (
    <>
      {items.map((item) => (
        <div key={item.id} className="exp-item">
          <div className="exp-head">
            <span className="grip">
              <IconGrip />
            </span>
            <b style={{ fontSize: 14 }}>{item.title} - {item.company}</b>
            <span className="del" onClick={() => onRemove(item.id)} role="button" aria-label="Удалить опыт">
              <IconTrash />
            </span>
          </div>
          <div className="form-grid2">
            <div className="input-wrap">
              <label className="input-label">Период</label>
              <input className="input" defaultValue={item.period} />
            </div>
            <div className="input-wrap">
              <label className="input-label">Локация</label>
              <input className="input" defaultValue={item.location} />
            </div>
          </div>
          {item.description && (
            <div className="input-wrap">
              <label className="input-label">Описание</label>
              <textarea className="input" rows={2} defaultValue={item.description} />
            </div>
          )}
        </div>
      ))}
    </>
  );
}

// ─── Resume paper preview ─────────────────────────────────────────────────────

function ResumePaper({
  mode,
  contacts,
  skills,
  experience,
}: {
  mode: 'pretty' | 'ats';
  contacts: typeof MOCK_MOCK_contacts;
  skills: string[];
  experience: ExpItem[];
}) {
  return (
    <div className={`paper${mode === 'ats' ? ' ats' : ''}`}>
      <div className="pname">{contacts.name}</div>
      <div className="prole">{contacts.role}</div>
      {/* MOCK-MOCK: contacts from parsed.contacts */}
      <div className="pcontacts">
        <span>{contacts.email}</span>
        <span>{contacts.phone}</span>
        <span>Москва</span>
      </div>
      <div className="psec">
        <div className="ph">Навыки</div>
        {/* MOCK-MOCK: skills from parsed.skills */}
        <div className="pskills">
          {skills.map((s) => (
            <span key={s} className="pskill">{s}</span>
          ))}
        </div>
      </div>
      <div className="psec">
        <div className="ph">Опыт работы</div>
        {/* MOCK-MOCK: experience from parsed.experience */}
        {experience.map((e) => (
          <div key={e.id} className="pexp">
            <div className="pt">{e.title} - {e.company}</div>
            <div className="pm">
              <span>{e.location}</span>
              <span>{e.period}</span>
            </div>
            {e.description && <div className="pd">{e.description}</div>}
          </div>
        ))}
      </div>
    </div>
  );
}

// ─── Template gallery ─────────────────────────────────────────────────────────

function TemplateGallery({
  activeTemplate,
  activeColor,
  onSelectTemplate,
  onSelectColor,
}: {
  activeTemplate: string;
  activeColor: string;
  onSelectTemplate: (id: string) => void;
  onSelectColor: (color: string) => void;
}) {
  return (
    <Card className="ed-card">
      <h2 style={{ fontSize: 15.5, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 9 }}>
        <IconLayout />
        Шаблон
      </h2>
      {/* MOCK-MOCK: templates from GET /api/v1/resumes/templates */}
      <div className="tpl-gal">
        {MOCK_MOCK_templates.map((t) => (
          <div
            key={t.id}
            className={`tpl-opt${t.variant ? ' ' + t.variant : ''}${activeTemplate === t.id ? ' act' : ''}`}
            onClick={() => onSelectTemplate(t.id)}
            role="button"
            aria-label={t.name}
          >
            <div className="tprev">
              {t.id === 'sidebar' ? (
                <>
                  <div className="side" />
                  <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 3 }}>
                    <div className="b lg" />
                    <div className="b" />
                    <div className="b sm" />
                  </div>
                </>
              ) : t.id === 'center' ? (
                <>
                  <div className="b lg" style={{ margin: '0 auto' }} />
                  <div className="b sm" style={{ margin: '0 auto' }} />
                  <div className="b" />
                </>
              ) : (
                <>
                  <div className="b lg" />
                  <div className="b sm" />
                  <div className="b" />
                  <div className="b sm" />
                </>
              )}
            </div>
            <div className="tnm">{t.name}</div>
          </div>
        ))}
      </div>
      {/* MOCK-MOCK: theme colors - replace with template.themes from GET /api/v1/resumes/templates */}
      <div className="theme-dots">
        {MOCK_MOCK_theme_colors.map((c) => (
          <span
            key={c}
            className={`tdot${activeColor === c ? ' act' : ''}`}
            style={{ background: c }}
            onClick={() => onSelectColor(c)}
            role="button"
            aria-label={`Цвет ${c}`}
          />
        ))}
      </div>
    </Card>
  );
}

// ─── ATS score ring ───────────────────────────────────────────────────────────

function AtsRing({ score }: { score: number }) {
  const r = 30;
  const circ = 2 * Math.PI * r;
  const offset = circ - (circ * score) / 100;
  const color = score >= 80 ? 'var(--ok)' : score >= 60 ? 'var(--warn)' : 'var(--danger)';
  return (
    <svg className="ats-ring" width="72" height="72" viewBox="0 0 72 72">
      <circle cx="36" cy="36" r={r} fill="none" stroke="var(--surface2)" strokeWidth="8" />
      <circle
        cx="36" cy="36" r={r} fill="none"
        stroke={color} strokeWidth="8" strokeLinecap="round"
        strokeDasharray={circ} strokeDashoffset={offset}
        transform="rotate(-90 36 36)"
      />
      <text x="36" y="40" textAnchor="middle" fontFamily="Geist" fontSize="19" fontWeight="600" fill="var(--ink)">
        {score}
      </text>
    </svg>
  );
}

// ─── AI analysis block ────────────────────────────────────────────────────────

function AiAnalysisBlock({
  strengths,
  improvements,
  onAnalyze,
  loading,
}: {
  strengths: string[];
  improvements: string[];
  onAnalyze: () => void;
  loading: boolean;
}) {
  return (
    <div className="ai-block">
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 14 }}>
        <span className="ai-tag">
          <span className="sp"><IconBolt /></span>
          AI-разбор резюме
        </span>
        <button
          className="btn btn-secondary btn-sm"
          onClick={onAnalyze}
          disabled={loading}
        >
          <IconBolt />
          {loading ? 'Анализирую...' : 'Анализировать'}
        </button>
      </div>
      {/* MOCK-MOCK: ai analysis from POST /api/v1/resumes/{id}/analyze */}
      <div className="ai-cols" data-mock="MOCK-MOCK">
        <div className="ai-col good">
          <h4>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 14, height: 14 }}>
              <path d="M5 12l5 5L20 7" />
            </svg>
            Сильные стороны
          </h4>
          <ul>
            {strengths.map((s, i) => <li key={i}>{s}</li>)}
          </ul>
        </div>
        <div className="ai-col bad">
          <h4>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 14, height: 14 }}>
              <path d="M12 9v4M12 17h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" />
            </svg>
            Что улучшить
          </h4>
          <ul>
            {improvements.map((s, i) => <li key={i}>{s}</li>)}
          </ul>
        </div>
      </div>
    </div>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function ResumesPage() {
  const { data: resumes, isLoading } = useResumes();
  const analyzeResume = useAnalyzeResume();
  const exportPdf = useExportPdf();

  // MOCK-MOCK: active resume id - replace with resumes[0].id from GET /api/v1/resumes
  const activeResumeId = resumes?.[0]?.id ?? null;

  const [mode, setMode] = useState<'pretty' | 'ats'>('pretty');
  const [activeTemplate, setActiveTemplate] = useState('minimal');
  const [activeColor, setActiveColor] = useState('#2f6bff');

  // MOCK-MOCK: local editable state - replace with useResumeDetail(activeResumeId) + PATCH
  const [skills, setSkills] = useState(MOCK_MOCK_skills_init);
  const [experience, setExperience] = useState<ExpItem[]>(MOCK_MOCK_experience);

  function handleRemoveSkill(skill: string) {
    setSkills((prev) => prev.filter((s) => s !== skill));
  }

  function handleRemoveExp(id: string) {
    setExperience((prev) => prev.filter((e) => e.id !== id));
  }

  function handleAnalyze() {
    if (activeResumeId) {
      analyzeResume.mutate(activeResumeId);
    }
  }

  function handleExport() {
    if (activeResumeId) {
      exportPdf.mutate(
        { id: activeResumeId, mode },
        {
          onSuccess: (data) => {
            if (data?.url) window.open(data.url, '_blank');
          },
        },
      );
    }
  }

  return (
    <>
      <PageHeader
        crumb="Профиль"
        title="Резюме"
        // MOCK-MOCK: subtitle from active resume data
        sub="Backend Engineer - версия 3 - активно"
        actions={
          /* MOCK-MOCK: resume list from GET /api/v1/resumes */
          <select className="input" style={{ width: 'auto' }}>
            <option>Backend Engineer (v3)</option>
            <option>Python Developer (v2)</option>
            <option>+ Новое резюме</option>
          </select>
        }
      />

      {isLoading ? (
        <div className="rz-layout">
          <div className="editor">
            {[0, 1, 2].map((i) => <Card key={i} className="ed-card"><Skeleton height={120} /></Card>)}
          </div>
          <div className="preview-col">
            <Card><Skeleton height={400} /></Card>
          </div>
        </div>
      ) : (
        <div className="rz-layout">
          {/* EDITOR */}
          <div className="editor">
            {/* Upload zone */}
            <div className="upload">
              <span className="uic"><IconUpload /></span>
              <div style={{ flex: 1 }}>
                <div className="ut">Загрузить PDF или DOCX</div>
                <div className="uh">Распарсим в структуру автоматически - до 5 МБ</div>
              </div>
              <button className="btn btn-secondary btn-sm">Выбрать файл</button>
            </div>

            {/* Contacts */}
            <Card className="ed-card">
              <h2 style={{ fontSize: 15.5, marginBottom: 16, display: 'flex', alignItems: 'center', gap: 9 }}>
                <IconUser />
                Контакты
              </h2>
              {/* MOCK-MOCK: contact fields from parsed.contacts via GET /api/v1/resumes/{id} */}
              <div className="form-grid2">
                <div className="input-wrap">
                  <label className="input-label">Имя</label>
                  <input className="input" defaultValue={MOCK_MOCK_contacts.name} />
                </div>
                <div className="input-wrap">
                  <label className="input-label">Должность</label>
                  <input className="input" defaultValue={MOCK_MOCK_contacts.role} />
                </div>
                <div className="input-wrap">
                  <label className="input-label">Email</label>
                  <input className="input" defaultValue={MOCK_MOCK_contacts.email} />
                </div>
                <div className="input-wrap">
                  <label className="input-label">Телефон</label>
                  <input className="input" defaultValue={MOCK_MOCK_contacts.phone} />
                </div>
              </div>
            </Card>

            {/* Skills */}
            <Card className="ed-card">
              <h2 style={{ fontSize: 15.5, marginBottom: 16, display: 'flex', alignItems: 'center', gap: 9 }}>
                <IconStar />
                Навыки
                <span style={{ flex: 1 }} />
              </h2>
              {/* MOCK-MOCK: skills from parsed.skills via GET /api/v1/resumes/{id} */}
              <SkillsEditor skills={skills} onRemove={handleRemoveSkill} />
            </Card>

            {/* Experience */}
            <Card className="ed-card">
              <h2 style={{ fontSize: 15.5, marginBottom: 16, display: 'flex', alignItems: 'center', gap: 9 }}>
                <IconBriefcase />
                Опыт работы
                <span style={{ flex: 1 }} />
                <span
                  className="add"
                  role="button"
                  style={{ fontFamily: 'Geist Mono', fontSize: 11.5, color: 'var(--accent)', fontWeight: 500, cursor: 'pointer', display: 'inline-flex', alignItems: 'center', gap: 4 }}
                >
                  <IconPlus />
                  Добавить
                </span>
              </h2>
              {/* MOCK-MOCK: experience from parsed.experience via GET /api/v1/resumes/{id} */}
              <ExperienceEditor items={experience} onRemove={handleRemoveExp} />
            </Card>

            {/* AI analysis */}
            {/* MOCK-MOCK: analysis data from POST /api/v1/resumes/{id}/analyze */}
            <AiAnalysisBlock
              strengths={MOCK_MOCK_ai_analysis.strengths}
              improvements={MOCK_MOCK_ai_analysis.improvements}
              onAnalyze={handleAnalyze}
              loading={analyzeResume.isPending}
            />
          </div>

          {/* PREVIEW COLUMN */}
          <aside className="preview-col">
            {/* Toolbar */}
            <Card className="prev-toolbar">
              <div className="mode-seg">
                <button
                  className={mode === 'pretty' ? 'act' : ''}
                  onClick={() => setMode('pretty')}
                >
                  <IconSmile />
                  Красивое
                </button>
                <button
                  className={mode === 'ats' ? 'act' : ''}
                  onClick={() => setMode('ats')}
                >
                  <IconDoc />
                  ATS-safe
                </button>
              </div>
              <span style={{ flex: 1 }} />
              <button
                className="btn btn-primary btn-sm"
                onClick={handleExport}
                disabled={exportPdf.isPending}
              >
                <IconDownload />
                {exportPdf.isPending ? 'Генерируем...' : 'Скачать PDF'}
              </button>
            </Card>

            {/* Resume paper preview */}
            {/* MOCK-MOCK: preview data from GET /api/v1/resumes/{id} parsed structure */}
            <ResumePaper
              mode={mode}
              contacts={MOCK_MOCK_contacts}
              skills={skills}
              experience={experience}
            />

            {/* Templates */}
            <TemplateGallery
              activeTemplate={activeTemplate}
              activeColor={activeColor}
              onSelectTemplate={setActiveTemplate}
              onSelectColor={setActiveColor}
            />

            {/* ATS check */}
            <Card>
              <div className="ats-score">
                {/* MOCK-MOCK: ATS score from POST /api/v1/resumes/{id}/ats-check */}
                <AtsRing score={MOCK_MOCK_ats.score} />
                <div className="ats-info">
                  <div className="at">ATS-совместимость: {MOCK_MOCK_ats.score}/100</div>
                  <div className="ad">Парсится хорошо, есть что подтянуть</div>
                </div>
              </div>
              {/* MOCK-MOCK: issues from POST /api/v1/resumes/{id}/ats-check */}
              <div className="ats-issues" data-mock="MOCK-MOCK">
                {MOCK_MOCK_ats.issues.map((issue, i) => (
                  <div key={i} className={`ats-issue ${issue.severity}`}>
                    <span className="ii">
                      {issue.severity === 'ok' ? <IconCheck /> : <IconWarn />}
                    </span>
                    {issue.text}
                  </div>
                ))}
              </div>
            </Card>
          </aside>
        </div>
      )}

      {/* Toggle for default resume (real endpoint: PATCH /api/v1/resumes/{id} is_active) */}
      <div style={{ display: 'none' }}>
        {/* MOCK-MOCK: default toggle placeholder */}
        <Toggle checked={true} onChange={() => {}} ariaLabel="Активное резюме" />
      </div>
    </>
  );
}
