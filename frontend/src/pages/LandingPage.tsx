import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  MagnifyingGlass, Robot, ListChecks, Bell,
  FileText, ChartBar, ArrowRight, Check,
} from '@phosphor-icons/react';
import '@/styles/landing.css';

/* ─── Nav items ─────────────────────────────────────────────────────────── */
const NAV_LINKS = [
  { href: '#features', label: 'Возможности' },
  { href: '#how',      label: 'Как работает' },
  { href: '#modules',  label: 'Модули' },
];

/* ─── Feature cards ─────────────────────────────────────────────────────── */
const FEATURES = [
  { Icon: MagnifyingGlass, title: 'Поиск вакансий AI', desc: 'Находит подходящие вакансии по навыкам и целям — раньше, чем вы об этом узнаете.' },
  { Icon: Robot,           title: 'Авто-отклики',      desc: 'Откликается на сотни вакансий каждый день с персональными сопроводительными.' },
  { Icon: ListChecks,      title: 'Трекинг откликов',  desc: 'Все заявки в одном месте — ни один ответ не потеряется.' },
  { Icon: Bell,            title: 'Умные уведомления', desc: 'Оповещения о новых совпадениях, обновлениях и возможностях для интервью.' },
  { Icon: FileText,        title: 'Оптимизатор резюме', desc: 'AI-рекомендации для адаптации резюме под ATS и требования работодателей.' },
  { Icon: ChartBar,        title: 'Продвинутая аналитика', desc: 'Видите, что работает, и улучшаете результат с каждой итерацией.' },
];

/* ─── Particle background: rotating 3-D sphere + free scatter ───────────── */
function ParticleCanvas() {
  const ref   = useRef<HTMLCanvasElement>(null);
  const mouse = useRef({ x: -9999, y: -9999 });

  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const c = ref.current;
    if (!c) return;
    const g = c.getContext('2d');
    if (!g) return;

    interface FreeP { x: number; y: number; vx: number; vy: number; r: number; a: number; }
    interface SphP  { ux: number; uy: number; uz: number; x: number; y: number; vx: number; vy: number; r: number; a: number; }

    const FREE_N = 70, SPH_N = 70;
    let free: FreeP[] = [], sph: SphP[] = [];
    let w = 0, h = 0, id = 0, angle = 0;

    function fibSphere(n: number): { ux: number; uy: number; uz: number }[] {
      const phi = (1 + Math.sqrt(5)) / 2;
      return Array.from({ length: n }, (_, i) => {
        const t = 2 * Math.PI * i / phi;
        const p = Math.acos(1 - 2 * (i + .5) / n);
        return { ux: Math.sin(p) * Math.cos(t), uy: Math.sin(p) * Math.sin(t), uz: Math.cos(p) };
      });
    }

    function sphGeom() {
      const SR = Math.min(w, h) * 0.18;
      return { cx: w * 0.73, cy: h * 0.28, SR };
    }

    function init() {
      free = Array.from({ length: FREE_N }, () => ({
        x: Math.random() * w, y: Math.random() * h,
        vx: (Math.random() - .5) * .4, vy: (Math.random() - .5) * .4,
        r: Math.random() * 1.8 + .9, a: Math.random() * .28 + .12,
      }));
      const { cx, cy, SR } = sphGeom();
      sph = fibSphere(SPH_N).map(u => ({
        ...u,
        x: cx + u.ux * SR, y: cy + u.uy * SR,
        vx: 0, vy: 0,
        r: Math.random() * 1.4 + .7,
        a: Math.random() * .22 + .18,
      }));
    }

    function resize() {
      w = c!.offsetWidth; h = c!.offsetHeight;
      const dpr = Math.min(window.devicePixelRatio, 2);
      c!.width = w * dpr; c!.height = h * dpr;
      g!.scale(dpr, dpr);
      if (!free.length) init();
    }

    function frame() {
      g!.clearRect(0, 0, w, h);
      angle += 0.0045;
      const mx = mouse.current.x, my = mouse.current.y;
      const REP = 145, SPR = 0.052, DMP = 0.91;
      const { cx, cy, SR } = sphGeom();
      const cosA = Math.cos(angle), sinA = Math.sin(angle);

      // sphere particles — spring toward rotating orbit, repel from cursor
      for (const p of sph) {
        const rx = p.ux * cosA + p.uz * sinA;      // Y-axis rotation
        const tx = cx + rx * SR, ty = cy + p.uy * SR;

        p.vx += (tx - p.x) * SPR;
        p.vy += (ty - p.y) * SPR;

        const dx = p.x - mx, dy = p.y - my, d = Math.hypot(dx, dy);
        if (d < REP && d > 0) { const f = ((REP - d) / REP) * 1.6; p.vx += dx / d * f; p.vy += dy / d * f; }

        p.vx *= DMP; p.vy *= DMP;
        const spd = Math.hypot(p.vx, p.vy);
        if (spd > 4.5) { p.vx = p.vx / spd * 4.5; p.vy = p.vy / spd * 4.5; }
        p.x += p.vx; p.y += p.vy;
      }

      // sphere connections
      for (let i = 0; i < sph.length; i++) for (let j = i + 1; j < sph.length; j++) {
        const d = Math.hypot(sph[i].x - sph[j].x, sph[i].y - sph[j].y), T = SR * 0.5;
        if (d < T) { g!.strokeStyle = `rgba(201,241,53,${(1 - d / T) * .22})`; g!.lineWidth = .7; g!.beginPath(); g!.moveTo(sph[i].x, sph[i].y); g!.lineTo(sph[j].x, sph[j].y); g!.stroke(); }
      }

      // sphere dots — depth-scaled brightness & size
      for (const p of sph) {
        const rz2 = -p.ux * sinA + p.uz * cosA, depth = (rz2 + 1) * .5;
        g!.beginPath(); g!.arc(p.x, p.y, Math.max(.3, p.r * (.45 + depth * .8)), 0, Math.PI * 2);
        g!.fillStyle = `rgba(201,241,53,${p.a * (.3 + depth * .7)})`; g!.fill();
      }

      // free particles — drift + wrap + cursor repulsion
      for (const p of free) {
        const dx = p.x - mx, dy = p.y - my, d = Math.hypot(dx, dy);
        if (d < REP && d > 0) { const f = ((REP - d) / REP) * .85; p.vx += dx / d * f; p.vy += dy / d * f; }
        p.vx *= .968; p.vy *= .968;
        p.vx += (Math.random() - .5) * .016; p.vy += (Math.random() - .5) * .016;
        const spd = Math.hypot(p.vx, p.vy);
        if (spd > 2) { p.vx = p.vx / spd * 2; p.vy = p.vy / spd * 2; }
        p.x += p.vx; p.y += p.vy;
        if (p.x < -10) p.x = w + 10; if (p.x > w + 10) p.x = -10;
        if (p.y < -10) p.y = h + 10; if (p.y > h + 10) p.y = -10;
      }

      for (let i = 0; i < free.length; i++) for (let j = i + 1; j < free.length; j++) {
        const d = Math.hypot(free[i].x - free[j].x, free[i].y - free[j].y);
        if (d < 88) { g!.strokeStyle = `rgba(201,241,53,${(1 - d / 88) * .10})`; g!.lineWidth = .5; g!.beginPath(); g!.moveTo(free[i].x, free[i].y); g!.lineTo(free[j].x, free[j].y); g!.stroke(); }
      }

      for (const p of free) {
        g!.beginPath(); g!.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        g!.fillStyle = `rgba(201,241,53,${p.a})`; g!.fill();
      }

      id = requestAnimationFrame(frame);
    }

    resize(); frame();
    const ro = new ResizeObserver(resize);
    ro.observe(c);
    return () => { cancelAnimationFrame(id); ro.disconnect(); };
  }, []);

  useEffect(() => {
    const onMove = (e: MouseEvent) => {
      const c = ref.current;
      if (!c) return;
      const rect = c.getBoundingClientRect();
      mouse.current = { x: e.clientX - rect.left, y: e.clientY - rect.top };
    };
    const onLeave = () => { mouse.current = { x: -9999, y: -9999 }; };
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseleave', onLeave);
    return () => { window.removeEventListener('mousemove', onMove); window.removeEventListener('mouseleave', onLeave); };
  }, []);

  return <canvas ref={ref} className="lp-particles" aria-hidden="true" />;
}

/* ─── Dashboard mockup ───────────────────────────────────────────────────── */
function DashboardMockup() {
  return (
    <div className="lp-mock-wrap">
      <div className="lp-mock-glow" aria-hidden="true" />
      <div className="lp-mock-frame">
        <div className="lp-mock-bar">
          <div className="lp-mock-dots">
            <span className="red" /><span className="yellow" /><span className="green" />
          </div>
          <div className="lp-mock-tabs">
            <span className="active">Дашборд</span>
            <span>Автопилот</span>
            <span>Аналитика</span>
          </div>
          <div className="lp-mock-plan">Тариф Elite</div>
        </div>
        <div className="lp-mock-body">
          <aside className="lp-mock-side">
            {['Дашборд','Открыть','Отклики','Совпадения','Алерты','Резюме','Аналитика','Настройки'].map((t, i) => (
              <div key={t} className={`lp-mock-nav${i === 0 ? ' active' : ''}`}>{t}</div>
            ))}
          </aside>
          <div className="lp-mock-main">
            <div className="lp-mock-kpis">
              {[
                { n: '24', l: 'Новых совпадений', delta: '+18% вчера' },
                { n: '16', l: 'Откликов',          delta: '+22% вчера' },
                { n: '4',  l: 'Интервью',           delta: '+33% вчера' },
                { n: '38%',l: 'Ответов',            delta: '+12% вчера' },
              ].map(k => (
                <div key={k.l} className="lp-mock-kpi">
                  <span className="lp-mock-kpi-n">{k.n}</span>
                  <span className="lp-mock-kpi-l">{k.l}</span>
                  <span className="lp-mock-kpi-d">{k.delta}</span>
                </div>
              ))}
            </div>
            <div className="lp-mock-cols">
              <div className="lp-mock-panel">
                <div className="lp-mock-panel-hd">
                  <span>Лучшие совпадения</span>
                  <span className="lp-mock-link">Все</span>
                </div>
                {[
                  { co: 'Яндекс', role: 'Senior Product Manager',  score: 98 },
                  { co: 'Сбер',   role: 'Product Strategy Lead',   score: 97 },
                  { co: 'VK',     role: 'Growth Marketing Manager', score: 95 },
                ].map(c => (
                  <div key={c.co} className="lp-mock-row">
                    <div className="lp-mock-avatar">{c.co[0]}</div>
                    <div className="lp-mock-row-info">
                      <span className="lp-mock-row-role">{c.role}</span>
                      <span className="lp-mock-row-co">{c.co} · Удалённо</span>
                    </div>
                    <div className="lp-mock-row-score">{c.score}%</div>
                  </div>
                ))}
              </div>
              <div className="lp-mock-panel">
                <div className="lp-mock-panel-hd"><span>Трекер откликов</span></div>
                <div className="lp-mock-donut-wrap">
                  <svg viewBox="0 0 80 80" className="lp-mock-donut">
                    <circle cx="40" cy="40" r="30" fill="none" stroke="rgba(255,255,255,.06)" strokeWidth="12" />
                    <circle cx="40" cy="40" r="30" fill="none" stroke="#C9F135" strokeWidth="12"
                      strokeDasharray="94 94" strokeDashoffset="23" strokeLinecap="round"
                      transform="rotate(-90 40 40)" />
                    <text x="40" y="43" textAnchor="middle" fill="#fff" fontSize="14" fontWeight="800">16</text>
                  </svg>
                  <div className="lp-mock-legend">
                    {[['Отправлено','10','#C9F135'],['Интервью','4','#60a5fa'],['Оффер','1','#34d399'],['Отказ','1','#f87171']].map(([l,n,c]) => (
                      <div key={l} className="lp-mock-leg-row">
                        <span className="lp-mock-leg-dot" style={{ background: c }} />
                        <span className="lp-mock-leg-l">{l}</span>
                        <span className="lp-mock-leg-n">{n}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
            <div className="lp-mock-scan">
              <span className="lp-mock-scan-dot" />
              <span className="lp-mock-scan-text">AI сканирование... Ищу следующую возможность</span>
              <div className="lp-mock-wave" aria-hidden="true">
                {Array.from({ length: 20 }).map((_, i) => (
                  <span key={i} className="lp-mock-wave-bar" style={{ animationDelay: `${i * 60}ms` }} />
                ))}
              </div>
              <span className="lp-mock-scan-live">Онлайн</span>
            </div>
          </div>
        </div>
        <div className="lp-mock-status">
          <span><Check size={10} weight="bold" color="#C9F135" /> 24 новых совпадения</span>
          <span><Check size={10} weight="bold" color="#C9F135" /> 2 отклика отправлены</span>
          <span><Check size={10} weight="bold" color="#C9F135" /> Интервью завтра в 10:00</span>
        </div>
      </div>
    </div>
  );
}

/* ─── App module visuals ─────────────────────────────────────────────────── */
function ModuleMatches() {
  const jobs = [
    { co: 'Яндекс', role: 'Senior Python Dev', score: 98, tag: 'Remote' },
    { co: 'Ozon',   role: 'Backend Engineer',   score: 93, tag: 'Hybrid' },
    { co: 'Авито',  role: 'ML Engineer',        score: 89, tag: 'Remote' },
    { co: 'VK',     role: 'Staff Engineer',     score: 85, tag: 'Office' },
  ];
  return (
    <div className="lp-mod-inner">
      <div className="lp-mod-topbar">
        <span className="lp-mod-title">Подбор вакансий</span>
        <span className="lp-mod-count lp-green">47 новых</span>
      </div>
      <div className="lp-mod-list">
        {jobs.map((j, i) => (
          <div key={i} className="lp-mod-job">
            <div className="lp-mod-job-av">{j.co[0]}</div>
            <div className="lp-mod-job-info">
              <span className="lp-mod-job-role">{j.role}</span>
              <span className="lp-mod-job-co">{j.co} · {j.tag}</span>
            </div>
            <div className="lp-mod-job-score" style={{ opacity: 0.5 + j.score * 0.005 }}>{j.score}%</div>
          </div>
        ))}
      </div>
      <div className="lp-mod-footer">
        <span className="lp-mod-pill">AI обновляет каждые 10 мин</span>
      </div>
    </div>
  );
}

function ModuleChat() {
  return (
    <div className="lp-mod-inner">
      <div className="lp-mod-topbar">
        <span className="lp-mod-title">AI Ассистент</span>
        <span className="lp-mod-dot-live" />
      </div>
      <div className="lp-mod-chat">
        <div className="lp-mod-msg user">Найди Python senior remote</div>
        <div className="lp-mod-msg bot">
          Нашёл <span className="lp-green">12 вакансий</span> с мэтчем 78-98%.<br />
          Лучшая: Яндекс, 98% совпадение.
        </div>
        <div className="lp-mod-msg user">Отправь топ-3</div>
        <div className="lp-mod-msg bot">
          <span className="lp-green">3 отклика отправлены</span> с персональными сопроводительными. Ожидаем ответы.
        </div>
        <div className="lp-mod-typing"><span/><span/><span/></div>
      </div>
    </div>
  );
}

function ModuleAnalytics() {
  const bars = [32, 48, 41, 67, 53, 81, 72, 58, 88, 64, 76, 90];
  const months = ['Янв','Фев','Мар','Апр','Май','Июн','Июл','Авг','Сен','Окт','Ноя','Дек'];
  return (
    <div className="lp-mod-inner">
      <div className="lp-mod-topbar">
        <span className="lp-mod-title">Аналитика</span>
        <span className="lp-green" style={{ fontSize: 11 }}>↑ 24% этот месяц</span>
      </div>
      <div className="lp-mod-stats-row">
        <div className="lp-mod-stat"><span className="lp-mod-stat-n lp-green">347</span><span className="lp-mod-stat-l">откликов</span></div>
        <div className="lp-mod-stat"><span className="lp-mod-stat-n">38%</span><span className="lp-mod-stat-l">ответов</span></div>
        <div className="lp-mod-stat"><span className="lp-mod-stat-n">12</span><span className="lp-mod-stat-l">интервью</span></div>
      </div>
      <div className="lp-mod-bars">
        {bars.map((h, i) => (
          <div key={i} className="lp-mod-bar-col">
            <div className="lp-mod-bar-fill" style={{ height: `${h}%` }} />
            <span className="lp-mod-bar-label">{months[i]}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function ModuleAutopilot() {
  return (
    <div className="lp-mod-inner">
      <div className="lp-mod-topbar">
        <span className="lp-mod-title">Автопилот</span>
        <span className="lp-mod-status-on">Активен</span>
      </div>
      <div className="lp-mod-pipeline">
        {[
          { label: 'Поиск', val: 47, max: 50, color: '#C9F135' },
          { label: 'Оценка мэтча', val: 31, max: 47, color: '#60a5fa' },
          { label: 'Письма', val: 28, max: 31, color: '#a78bfa' },
          { label: 'Отправлено', val: 24, max: 28, color: '#34d399' },
        ].map(p => (
          <div key={p.label} className="lp-mod-pipe-row">
            <span className="lp-mod-pipe-label">{p.label}</span>
            <div className="lp-mod-pipe-track">
              <div className="lp-mod-pipe-bar" style={{ width: `${(p.val / 50) * 100}%`, background: p.color }} />
            </div>
            <span className="lp-mod-pipe-n">{p.val}</span>
          </div>
        ))}
      </div>
      <div className="lp-mod-footer">
        <span className="lp-mod-pill lp-mod-pill-green">24 отклика сегодня</span>
        <span className="lp-mod-pill">Лимит: 100/день</span>
      </div>
    </div>
  );
}

function ModuleFunnel() {
  const stages = [
    { name: 'Отправлено', n: 347, color: '#C9F135' },
    { name: 'Просмотрено', n: 132, color: '#60a5fa' },
    { name: 'Интервью', n: 12,  color: '#a78bfa' },
    { name: 'Оффер', n: 3,   color: '#34d399' },
  ];
  return (
    <div className="lp-mod-inner">
      <div className="lp-mod-topbar"><span className="lp-mod-title">Воронка откликов</span></div>
      <div className="lp-mod-funnel">
        {stages.map((s, i) => (
          <div key={i} className="lp-mod-funnel-stage">
            <div className="lp-mod-funnel-bar-wrap">
              <div
                className="lp-mod-funnel-bar"
                style={{ width: `${(s.n / 347) * 100}%`, background: s.color }}
              />
            </div>
            <div className="lp-mod-funnel-info">
              <span className="lp-mod-funnel-name">{s.name}</span>
              <span className="lp-mod-funnel-n" style={{ color: s.color }}>{s.n}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function ModuleLetter() {
  return (
    <div className="lp-mod-inner">
      <div className="lp-mod-topbar">
        <span className="lp-mod-title">AI Сопроводительное</span>
        <span className="lp-green" style={{ fontSize: 10 }}>GPT-4o</span>
      </div>
      <div className="lp-mod-letter">
        <div className="lp-mod-letter-meta">
          <span className="lp-mod-pill lp-mod-pill-green">Яндекс · Senior Dev</span>
          <span className="lp-mod-pill">98% мэтч</span>
        </div>
        <div className="lp-mod-letter-body">
          <div className="lp-mod-line" style={{ width: '92%' }} />
          <div className="lp-mod-line" style={{ width: '78%' }} />
          <div className="lp-mod-line" style={{ width: '86%' }} />
          <div className="lp-mod-line" style={{ width: '65%' }} />
          <div className="lp-mod-line lp-mod-line-short" style={{ width: '40%' }} />
        </div>
        <div className="lp-mod-letter-footer">
          <span className="lp-mod-cursor" />
          <span style={{ fontSize: 10, color: 'rgba(255,255,255,.3)' }}>генерирует...</span>
        </div>
      </div>
    </div>
  );
}

/* ─── Main page ──────────────────────────────────────────────────────────── */
export function LandingPage() {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const io = new IntersectionObserver(
      entries => entries.forEach(e => {
        if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
      }),
      { threshold: 0.05 },
    );
    root.querySelectorAll('.rv').forEach(el => io.observe(el));
    return () => io.disconnect();
  }, []);

  return (
    <div className="lp" ref={rootRef}>

      {/* ── Particle background (fixed, behind everything) ── */}
      <ParticleCanvas />

      {/* ── Nav ─────────────────────────────────────────────────────────── */}
      <nav className="lp-nav">
        <div className="lp-nav-in lp-w">
          <Link className="lp-brand" to="/">
            <span className="lp-logo-mark" aria-hidden="true">
              <Check size={14} weight="bold" color="#050a00" />
            </span>
            JobPilot
          </Link>
          <ul className="lp-nav-links">
            {NAV_LINKS.map(l => <li key={l.href}><a href={l.href}>{l.label}</a></li>)}
          </ul>
          <div className="lp-nav-r">
            <Link className="lp-link-login" to="/auth">Войти</Link>
            <Link className="lp-btn lp-btn-accent" to="/auth">
              Начать бесплатно <span className="lp-arrow-wrap"><ArrowRight size={13} weight="bold" /></span>
            </Link>
            <button
              className={`lp-burger${open ? ' is-open' : ''}`}
              onClick={() => setOpen(v => !v)}
              aria-label="Меню"
            >
              <span /><span /><span />
            </button>
          </div>
        </div>
      </nav>

      {/* mobile drawer */}
      <div className={`lp-drawer${open ? ' is-open' : ''}`}>
        {NAV_LINKS.map(l => (
          <a key={l.href} href={l.href} onClick={() => setOpen(false)}>{l.label}</a>
        ))}
        <Link className="lp-link-login" to="/auth" onClick={() => setOpen(false)}>Войти</Link>
        <Link className="lp-btn lp-btn-accent lp-btn-full" to="/auth" onClick={() => setOpen(false)}>
          Начать бесплатно
        </Link>
      </div>

      {/* ── Hero ─────────────────────────────────────────────────────────── */}
      <section className="lp-hero">
        <div className="lp-hero-l">
          <div className="lp-badge">
            <span className="lp-dot" />
            AI-POWERED · АВТО-ОТКЛИКИ · РЕАЛЬНЫЕ РЕЗУЛЬТАТЫ
          </div>
          <h1 className="lp-headline">
            Ваш AI-копилот для<br /><em>умного</em> поиска работы
          </h1>
          <p className="lp-lead">
            JobPilot находит нужные вакансии, подбирает автоматически,
            создаёт персональные отклики и отслеживает каждый шаг —
            чтобы вы получили следующую работу быстрее.
          </p>
          <div className="lp-hero-btns">
            <Link className="lp-btn lp-btn-accent" to="/auth">
              Начать бесплатно <span className="lp-arrow-wrap"><ArrowRight size={13} weight="bold" /></span>
            </Link>
            <a className="lp-btn lp-btn-outline" href="#how">
              Как работает <span className="lp-arrow-wrap lp-arrow-dark"><ArrowRight size={13} weight="bold" /></span>
            </a>
          </div>
          <div className="lp-trust">
            <span><Check size={15} weight="bold" color="#C9F135" /> Без карты</span>
            <span><Check size={15} weight="bold" color="#C9F135" /> Отмена в любой момент</span>
            <span><Check size={15} weight="bold" color="#C9F135" /> 150К+ пользователей</span>
          </div>
        </div>
        <div className="lp-hero-r">
          <DashboardMockup />
        </div>
      </section>

      {/* ── Logo wall ────────────────────────────────────────────────────── */}
      <div className="lp-logos rv">
        <p className="lp-logos-label">Используют специалисты из</p>
        <div className="lp-logos-row">
          {['Яндекс','Сбер','VK','Тинькофф','Ozon','Авито','Kaspersky'].map(name => (
            <span key={name} className="lp-logo-name">{name}</span>
          ))}
        </div>
      </div>

      {/* ── Features ─────────────────────────────────────────────────────── */}
      <section className="lp-sec" id="features">
        <div className="lp-w">
          <div className="lp-sec-hd rv">
            <h2>Мощные функции. <em className="lp-green">Лучшие результаты.</em></h2>
            <p>JobPilot берёт рутину на себя — вы сосредоточены на главном.</p>
          </div>
          <div className="lp-feat-grid">
            {FEATURES.map(({ Icon, title, desc }, i) => (
              <div key={title} className="lp-feat-card rv" style={{ transitionDelay: `${i * 60}ms` }}>
                <div className="lp-feat-icon">
                  <Icon size={22} weight="duotone" />
                </div>
                <h3>{title}</h3>
                <p>{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── How it works ─────────────────────────────────────────────────── */}
      <section className="lp-sec lp-sec-alt" id="how">
        <div className="lp-w">
          <div className="lp-sec-hd rv" style={{ textAlign: 'center', maxWidth: 540, margin: '0 auto 64px' }}>
            <h2>Как работает <em className="lp-green">JobPilot</em></h2>
          </div>
          <div className="lp-steps">
            {[
              { n: '1', h: 'Расскажите о себе',    p: 'Создайте профиль, загрузите резюме и настройте предпочтения по работе.' },
              { n: '2', h: 'AI делает всё за вас', p: 'Находим лучшие вакансии, создаём персональные отклики и отправляем их за вас.' },
              { n: '3', h: 'Получайте приглашения', p: 'Расслабьтесь, пока возможности сами приходят к вам. Готовьтесь и получайте офферы.' },
            ].map((s, i) => (
              <div key={s.n} className="lp-step rv" style={{ transitionDelay: `${i * 100}ms` }}>
                <span className="lp-step-n">{s.n}</span>
                <h3>{s.h}</h3>
                <p>{s.p}</p>
                {i < 2 && <span className="lp-step-arrow"><ArrowRight size={12} weight="bold" /></span>}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── App modules bento ────────────────────────────────────────────── */}
      <section className="lp-sec" id="modules">
        <div className="lp-w">
          <div className="lp-sec-hd rv">
            <h2>Всё нужное — <em className="lp-green">в одном окне</em></h2>
            <p>Шесть модулей. Один интерфейс. Полный контроль над поиском работы.</p>
          </div>
          <div className="lp-modules">
            <div className="lp-mod lp-mod-a rv"><ModuleMatches /></div>
            <div className="lp-mod lp-mod-b rv" style={{ transitionDelay: '60ms' }}><ModuleChat /></div>
            <div className="lp-mod lp-mod-c rv" style={{ transitionDelay: '100ms' }}><ModuleAnalytics /></div>
            <div className="lp-mod lp-mod-d rv" style={{ transitionDelay: '130ms' }}><ModuleAutopilot /></div>
            <div className="lp-mod lp-mod-e rv" style={{ transitionDelay: '160ms' }}><ModuleFunnel /></div>
            <div className="lp-mod lp-mod-f rv" style={{ transitionDelay: '190ms' }}><ModuleLetter /></div>
          </div>
        </div>
      </section>

      {/* ── CTA ───────────────────────────────────────────────────────────── */}
      <section className="lp-cta-sec rv">
        <div className="lp-w">
          <div className="lp-cta-box">
            <div className="lp-cta-glow" aria-hidden="true" />
            <div className="lp-cta-inner">
              <div className="lp-cta-icon" aria-hidden="true">
                <svg width="48" height="48" viewBox="0 0 48 48" fill="none">
                  <circle cx="24" cy="24" r="24" fill="rgba(201,241,53,.12)" />
                  <path d="M8 24L38 10L26 40L22 28L8 24Z" stroke="#C9F135" strokeWidth="2" strokeLinejoin="round" fill="rgba(201,241,53,.15)" />
                </svg>
              </div>
              <div className="lp-cta-text">
                <h2>Готовы найти свою <em className="lp-green">работу мечты?</em></h2>
                <p>Пусть JobPilot станет вашим копилотом и снимет стресс поиска работы.</p>
              </div>
              <div className="lp-cta-actions">
                <Link className="lp-btn lp-btn-accent" to="/auth">
                  Начать бесплатно <span className="lp-arrow-wrap"><ArrowRight size={13} weight="bold" /></span>
                </Link>
                <span className="lp-cta-note">Без карты</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ── Footer ────────────────────────────────────────────────────────── */}
      <footer className="lp-footer">
        <div className="lp-w lp-footer-in">
          <div className="lp-footer-brand">
            <Link className="lp-brand" to="/">
              <span className="lp-logo-mark"><Check size={14} weight="bold" color="#050a00" /></span>
              JobPilot
            </Link>
            <p>Ваш AI-копилот для умного поиска работы. Автоматизируем поиск, отклики и трекинг — чтобы вы быстрее получили оффер.</p>
            <div className="lp-footer-socials">
              {['X','in','ig','yt'].map(s => (
                <a key={s} href="#" aria-label={s} className="lp-social">{s}</a>
              ))}
            </div>
          </div>
          <div className="lp-footer-cols">
            <div>
              <h4>Продукт</h4>
              <a href="#features">Возможности</a>
              <a href="#how">Как работает</a>
              <a href="#modules">Модули</a>
              <a href="#">Обновления</a>
            </div>
            <div>
              <h4>Ресурсы</h4>
              <a href="#">Блог</a>
              <a href="#">Советы по карьере</a>
              <a href="#">Центр помощи</a>
              <a href="#">Шаблоны</a>
            </div>
            <div>
              <h4>Компания</h4>
              <a href="#">О нас</a>
              <a href="#">Карьера</a>
              <a href="#">Контакты</a>
              <a href="#">Пресса</a>
            </div>
            <div>
              <h4>Правовое</h4>
              <a href="#">Конфиденциальность</a>
              <a href="#">Условия</a>
              <a href="#">Безопасность</a>
            </div>
          </div>
          <div className="lp-footer-sub">
            <h4>Оставайтесь в курсе</h4>
            <p>Лучшие советы по поиску работы прямо на почту.</p>
            <div className="lp-footer-email">
              <input type="email" placeholder="Ваш email" aria-label="Email" />
              <button type="button" aria-label="Подписаться">
                <ArrowRight size={16} weight="bold" />
              </button>
            </div>
          </div>
        </div>
        <div className="lp-w lp-footer-b">
          <span>© 2025 JobPilot. Все права защищены.</span>
        </div>
      </footer>
    </div>
  );
}
