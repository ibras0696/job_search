import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import '@/styles/landing.css';

// Public marketing landing - 1:1 port of design/app/landing-isometric.html (TZ §22).
// Isometric scroll-assembly scene + parallax tilt + reveal-on-scroll, all GPU-safe
// (transform/opacity only). CTAs route into the app at /auth.

function toggleTheme() {
  const next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = next;
  try {
    localStorage.setItem('jp-theme', next);
  } catch {
    /* storage unavailable */
  }
}

function ThemeButton() {
  return (
    <button className="tbtn" onClick={toggleTheme} aria-label="Сменить тему">
      <svg className="sun" viewBox="0 0 24 24">
        <circle cx="12" cy="12" r="4.5" />
        <path
          d="M12 2v2M12 20v2M4 12H2M22 12h-2M5 5l1.5 1.5M17.5 17.5L19 19M19 5l-1.5 1.5M6.5 17.5L5 19"
          strokeLinecap="round"
        />
      </svg>
      <svg className="moon" viewBox="0 0 24 24">
        <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </button>
  );
}

function BrandMark() {
  return (
    <span className="mk">
      <svg viewBox="0 0 24 24">
        <path d="M5 19L12 5l7 14M8.5 14h7" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </span>
  );
}

const NAV_LINKS = [
  { href: '#how', label: 'Как работает' },
  { href: '#features', label: 'Возможности' },
  { href: '#sources', label: 'Платформы' },
];

export function LandingPage() {
  const [menuOpen, setMenuOpen] = useState(false);
  const trackRef = useRef<HTMLElement>(null);
  const sceneRef = useRef<HTMLDivElement>(null);
  const stackRef = useRef<HTMLDivElement>(null);
  const cueRef = useRef<HTMLSpanElement>(null);
  const rootRef = useRef<HTMLDivElement>(null);

  // Reveal-on-scroll for .rv elements (IntersectionObserver, not scroll listener).
  useEffect(() => {
    const root = rootRef.current;
    if (!root) return;
    const io = new IntersectionObserver(
      (entries) =>
        entries.forEach((e) => {
          if (e.isIntersecting) {
            e.target.classList.add('in');
            io.unobserve(e.target);
          }
        }),
      { threshold: 0.12 },
    );
    root.querySelectorAll('.rv').forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, []);

  // Scroll-assembly: plates fade in and stack loosely as the pinned hero scrolls.
  useEffect(() => {
    const track = trackRef.current;
    const scene = sceneRef.current;
    const cue = cueRef.current;
    if (!track || !scene) return;
    const bigScreen =
      matchMedia('(min-width:861px)').matches && !matchMedia('(prefers-reduced-motion:reduce)').matches;
    if (!bigScreen) return;

    const plates = [...scene.querySelectorAll<HTMLElement>('.plate')];
    const labs = [...scene.querySelectorAll<HTMLElement>('.lab')];
    scene.classList.add('smode');
    const REST = [0, 118, 236];
    const SEG: [number, number][] = [
      [0.02, 0.22],
      [0.3, 0.26],
      [0.6, 0.28],
    ];
    const DRIFT = 72;
    const clamp = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
    const easeOut = (t: number) => 1 - Math.pow(1 - t, 3);
    let queued = false;

    function apply() {
      queued = false;
      const total = track!.offsetHeight - innerHeight;
      const p = total > 0 ? clamp(-track!.getBoundingClientRect().top / total) : 0;
      plates.forEach((pl, i) => {
        const pin = easeOut(clamp((p - SEG[i][0]) / SEG[i][1]));
        pl.style.opacity = pin.toFixed(3);
        pl.style.transform = `translateZ(${(REST[i] + (1 - pin) * DRIFT).toFixed(1)}px)`;
        const l = labs[i];
        if (l) {
          const on = pin > 0.55;
          l.style.opacity = on ? '1' : '0';
          l.style.transform = on ? 'none' : 'translateY(8px)';
        }
      });
      scene!.classList.toggle('assembled', p > 0.9);
      if (cue) cue.style.opacity = String(clamp(1 - p * 5));
    }
    const onScroll = () => {
      if (!queued) {
        queued = true;
        requestAnimationFrame(apply);
      }
    };
    addEventListener('scroll', onScroll, { passive: true });
    addEventListener('resize', onScroll, { passive: true });
    apply();
    return () => {
      removeEventListener('scroll', onScroll);
      removeEventListener('resize', onScroll);
    };
  }, []);

  // Pointer parallax tilt of the isometric stack (fine pointers only).
  useEffect(() => {
    const stack = stackRef.current;
    if (!stack) return;
    const fine = matchMedia('(pointer:fine)').matches && !matchMedia('(prefers-reduced-motion:reduce)').matches;
    if (!fine) return;
    let sx = 0;
    let sy = 0;
    let cx = 0;
    let cy = 0;
    let raf = 0;
    const onMove = (e: PointerEvent) => {
      sx = e.clientX / innerWidth - 0.5;
      sy = e.clientY / innerHeight - 0.5;
    };
    const loop = () => {
      cx += (sx - cx) * 0.06;
      cy += (sy - cy) * 0.06;
      stack.style.transform = `rotateX(${56 - cy * 10}deg) rotateZ(${-44 + cx * 10}deg)`;
      raf = requestAnimationFrame(loop);
    };
    addEventListener('pointermove', onMove, { passive: true });
    raf = requestAnimationFrame(loop);
    return () => {
      removeEventListener('pointermove', onMove);
      cancelAnimationFrame(raf);
    };
  }, []);

  return (
    <div className="iso-landing" ref={rootRef}>
      <div className="glow-bg" />

      <nav className="nav">
        <div className="wrap nav-in">
          <Link className="brand" to="/">
            <BrandMark />
            JobPilot
          </Link>
          <div className="nav-links">
            {NAV_LINKS.map((l) => (
              <a key={l.href} href={l.href}>
                {l.label}
              </a>
            ))}
          </div>
          <div className="nav-right">
            <ThemeButton />
            <Link className="tbtn loginbtn" to="/auth" aria-label="Войти">
              <svg
                viewBox="0 0 24 24"
                width="16"
                height="16"
                stroke="currentColor"
                fill="none"
                strokeWidth="1.8"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <circle cx="12" cy="8" r="3.5" />
                <path d="M4 20c0-3.9 3.6-7 8-7s8 3.1 8 7" />
              </svg>
            </Link>
            <Link
              className="btn btn-primary navcta"
              to="/auth"
              style={{ padding: '9px 14px 9px 18px', fontSize: 14, gap: 10 }}
            >
              Начать
              <span className="btn-icon">
                <svg viewBox="0 0 24 24">
                  <path d="M7 17L17 7M17 7H9M17 7v8" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </span>
            </Link>
            <button
              className={`burger${menuOpen ? ' x' : ''}`}
              onClick={() => setMenuOpen((v) => !v)}
              aria-label="Меню"
            >
              <span />
              <span />
              <span />
            </button>
          </div>
        </div>
      </nav>

      <div className={`mmenu${menuOpen ? ' open' : ''}`}>
        <div className="mgrp">Навигация</div>
        {NAV_LINKS.map((l, i) => (
          <a
            key={l.href}
            className="ml"
            href={l.href}
            style={{ '--i': i } as React.CSSProperties}
            onClick={() => setMenuOpen(false)}
          >
            <span>{l.label}</span>
            <svg viewBox="0 0 24 24">
              <path d="M9 6l6 6-6 6" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </a>
        ))}
        <div className="mgrp">Аккаунт</div>
        <Link className="ml" to="/auth" style={{ '--i': 3 } as React.CSSProperties} onClick={() => setMenuOpen(false)}>
          <span>Войти</span>
          <svg viewBox="0 0 24 24">
            <path d="M9 6l6 6-6 6" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </Link>
        <Link className="mcta btn btn-primary" to="/auth" style={{ '--i': 4 } as React.CSSProperties}>
          Начать бесплатно
        </Link>
      </div>

      <header className="hero">
        <div className="wrap">
          <span className="eyebrow">
            <span className="d" />
            Open-source автопилот для IT
          </span>
          <h1>
            Поток вакансий, который сам <span className="acc">превращается в отклики</span>
          </h1>
          <p className="lead">
            Площадки внизу, AI-ядро в центре, отправленные отклики сверху. Данные идут по системе, пока ты
            занимаешься своими делами.
          </p>
          <div className="actions">
            <Link className="btn btn-primary" to="/auth">
              Запустить автопилот
            </Link>
            <a className="btn btn-ghost" href="#how">
              Как это работает
            </a>
          </div>
        </div>
      </header>

      <section className="scene-track" ref={trackRef}>
        <div className="scene-sticky">
          <div className="scene" ref={sceneRef} aria-hidden="true">
            <div className="stack" ref={stackRef}>
              <div className="plate p-bottom" data-plate="0">
                <div className="pcontent-col">
                  <div className="ptitle">Площадки</div>
                  <div className="prow">
                    <span className="pdot">hh</span>
                    <span className="pdot">SJ</span>
                    <span className="pdot">Хб</span>
                    <span className="pdot">Av</span>
                  </div>
                </div>
              </div>
              <div className="plate p-mid" data-plate="1">
                <div className="pcontent-col">
                  <span className="core">AI</span>
                  <div className="ptitle">Скоринг · мэтч резюме</div>
                </div>
              </div>
              <div className="plate p-top" data-plate="2">
                <div className="pcontent-col">
                  <div className="pstat">47</div>
                  <div className="ptitle">Откликов сегодня</div>
                  <div className="appcol" style={{ marginTop: 4 }}>
                    <span className="appbar">
                      <i />
                      <b />
                    </span>
                    <span className="appbar">
                      <i />
                      <b />
                    </span>
                    <span className="appbar">
                      <i />
                      <b />
                    </span>
                  </div>
                </div>
              </div>
              <span className="packet" />
              <span className="packet p2" />
              <span className="packet p3" />
            </div>
            <span className="lab l1">
              <span className="d" />
              Площадки · hh.ru
            </span>
            <span className="lab l2">
              <span className="d" />
              AI-ядро · скоринг
            </span>
            <span className="lab l3">
              <span className="d" />
              Отклики отправлены
            </span>
            <span className="scroll-cue" ref={cueRef}>
              <span className="m">листай, слои собираются</span>
              <span className="ar" />
            </span>
          </div>
        </div>
      </section>

      <section className="sec" id="features">
        <div className="wrap">
          <div className="sec-head rv">
            <span className="eyebrow">
              <span className="d" />
              Возможности
            </span>
            <h2 style={{ marginTop: 14 }}>Каждый слой системы делает свою работу</h2>
            <p>От скана вакансий до приглашения на интервью. Всё закрыто автоматикой.</p>
          </div>
          <div className="feats">
            <div className="feat rv">
              <div className="icube">
                <i />
              </div>
              <h3>Авто-отклики</h3>
              <p>Отклики уходят через официальный API площадок. Легально, по лимитам, в фоне.</p>
            </div>
            <div className="feat rv">
              <div className="icube">
                <i />
              </div>
              <h3>AI-сопроводительные</h3>
              <p>Письмо под каждый стек и опыт. Свой ключ: OpenAI, Claude, DeepSeek, Timeweb.</p>
            </div>
            <div className="feat rv">
              <div className="icube">
                <i />
              </div>
              <h3>Аналитика и лиды</h3>
              <p>Воронка откликов и ответы по площадкам. Видишь, куда стоит откликаться.</p>
            </div>
            <div className="feat wide rv">
              <div>
                <div className="icube">
                  <i />
                </div>
                <h3>AI-ассистент подбирает вакансии под резюме</h3>
                <p>
                  Спроси на естественном языке - достанет подходящие вакансии с подключённых площадок, объяснит
                  мэтч и подскажет, что подтянуть в резюме.
                </p>
              </div>
              <div className="ph">
                <img src="https://picsum.photos/seed/jobpilot-iso/760/430" alt="" />
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="sec" id="how">
        <div className="wrap">
          <div className="sec-head rv">
            <h2>Четыре шага, дальше работает автопилот</h2>
          </div>
          <div className="steps">
            <div className="step rv">
              <div className="n">01</div>
              <h3>Находит вакансии</h3>
              <p>Сканирует площадки с API в приоритете по фильтрам.</p>
            </div>
            <div className="step rv">
              <div className="n">02</div>
              <h3>Оценивает мэтч</h3>
              <p>AI сверяет с резюме, ставит скор, отсекает мимо.</p>
            </div>
            <div className="step rv">
              <div className="n">03</div>
              <h3>Пишет и шлёт</h3>
              <p>Генерит сопроводительное и отправляет отклик.</p>
            </div>
            <div className="step rv">
              <div className="n">04</div>
              <h3>Ведёт дальше</h3>
              <p>Собирает ответы, делает follow-up, готовит к интервью.</p>
            </div>
          </div>
        </div>
      </section>

      <section className="sec" id="sources">
        <div className="wrap">
          <div className="sec-head rv">
            <span className="eyebrow">
              <span className="d" />
              Честно про площадки
            </span>
            <h2 style={{ marginTop: 14 }}>API в приоритете, парсинг - по желанию</h2>
            <p>Где есть официальный API - автоотклик легален. Остальное опционально и помечено явно.</p>
          </div>
          <div className="feats">
            <div className="feat rv">
              <h3 style={{ fontSize: 17 }}>Официальный API</h3>
              <p style={{ marginTop: 8 }}>hh.ru, SuperJob, Adzuna, Jooble. Авто-отклики легально, через API.</p>
            </div>
            <div className="feat rv">
              <h3 style={{ fontSize: 17 }}>Парсинг, опционально</h3>
              <p style={{ marginTop: 8 }}>LinkedIn, Хабр, Avito - на свой риск, помечены, отключаемы.</p>
            </div>
            <div className="feat rv">
              <h3 style={{ fontSize: 17 }}>Свой провайдер AI</h3>
              <p style={{ marginTop: 8 }}>OpenAI, Claude, DeepSeek, Timeweb. Ключ в интерфейсе, без вендор-лока.</p>
            </div>
          </div>
        </div>
      </section>

      <section className="cta">
        <div className="cta-in rv">
          <h2>Перестань копировать сопроводительные вручную</h2>
          <p>Поставь по Docker Compose, подключи hh.ru и запусти автопилот. Бесплатно и навсегда.</p>
          <div className="actions">
            <Link className="btn btn-primary" to="/auth">
              Запустить автопилот
            </Link>
            <a className="btn btn-ghost" href="https://github.com" target="_blank" rel="noreferrer">
              GitHub
            </a>
          </div>
        </div>
      </section>

      <footer>
        <div className="wrap">
          <div className="foot">
            <div style={{ maxWidth: 260 }}>
              <Link className="brand" to="/">
                <BrandMark />
                JobPilot
              </Link>
              <p style={{ marginTop: 14, fontSize: 14, color: 'var(--muted)', lineHeight: 1.55 }}>
                Open-source автопилот поиска работы для IT. Со своим AI-ключом, без подписок.
              </p>
            </div>
            <div className="col">
              <h4>Продукт</h4>
              <a href="#how">Как работает</a>
              <a href="#features">Возможности</a>
              <Link to="/auth">Авто-отклики</Link>
              <a href="#sources">Платформы</a>
            </div>
            <div className="col">
              <h4>Ресурсы</h4>
              <a href="#">Документация</a>
              <a href="#">API-контракты</a>
              <a href="#">Self-hosting</a>
              <a href="https://github.com" target="_blank" rel="noreferrer">
                GitHub
              </a>
            </div>
            <div className="col">
              <h4>Правовое</h4>
              <Link to="/policy">Конфиденциальность</Link>
              <Link to="/policy">152-ФЗ</Link>
              <a href="#">Лицензия</a>
            </div>
          </div>
          <div className="foot-b">
            <span>© 2026 JobPilot · MIT License</span>
            <span>Сделано для тех, кто ищет, а не рассылает</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
