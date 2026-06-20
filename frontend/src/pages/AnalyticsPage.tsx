import { useState, useRef, useEffect } from 'react';
import {
  ArrowUp,
  ArrowDown,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Card, Skeleton } from '@/components/ui';
import { useAnalyticsOverview, useAnalyticsFunnel } from '@/lib/hooks/useAnalytics';
import type { FunnelStage } from '@/lib/api/analytics';

// AnalyticsPage - 1:1 with design/app/analytics.html (TZ §22).
// KPI data: GET /api/v1/analytics/me/overview (real endpoint).
// Funnel data: GET /api/v1/analytics/me/funnel (real endpoint).
// Line chart and donut: MOCK-MOCK (no timeseries/platform endpoint yet).
// Platform bars: MOCK-MOCK.

// ─── MOCK-MOCK: timeseries for line chart ─────────────────────────────────────
// Replace with GET /api/v1/analytics/me/timeseries?metric=sent&period=month
const MOCK_MOCK_sent = [8, 12, 9, 14, 18, 15, 20, 17, 22, 19, 25, 21, 28, 24, 30, 27, 33, 29, 35, 31, 38, 34, 40, 37, 42, 39, 45, 41, 48, 44];
const MOCK_MOCK_replied = [2, 4, 3, 5, 7, 5, 8, 6, 9, 7, 11, 8, 12, 10, 13, 11, 15, 12, 16, 13, 18, 15, 19, 16, 21, 18, 22, 19, 24, 21];

// ─── MOCK-MOCK: platform breakdown ────────────────────────────────────────────
// Replace with GET /api/v1/analytics/me/by-platform?period=month
const MOCK_MOCK_platforms = [
  { source: 'hh.ru', rate: 58 },
  { source: 'SuperJob', rate: 40 },
  { source: 'Хабр', rate: 33 },
  { source: 'Avito', rate: 22 },
];

// ─── MOCK-MOCK: lead source donut ─────────────────────────────────────────────
// Replace with GET /api/v1/analytics/me/by-platform?metric=leads
const MOCK_MOCK_leadSources = [
  { label: 'hh.ru', pct: 54, color: 'var(--accent)' },
  { label: 'SuperJob', pct: 27, color: 'var(--ok)' },
  { label: 'Хабр', pct: 13, color: 'var(--accent2)' },
  { label: 'прочее', pct: 6, color: 'var(--surface2)' },
];

// ─── Period selector ─────────────────────────────────────────────────────────

const PERIODS = [
  { id: 'week', label: 'Неделя' },
  { id: 'month', label: 'Месяц' },
  { id: 'quarter', label: 'Квартал' },
];

// ─── KPI cards ───────────────────────────────────────────────────────────────

interface KpiItem {
  label: string;
  value: string | number;
  delta: string;
  up: boolean;
}

function KpiCard({ item, delay = 0 }: { item: KpiItem; delay?: number }) {
  return (
    <div className="an-kpi" style={{ animationDelay: `${delay}ms` }}>
      <div className="an-kpi-inner">
        <div className="an-kpi-l">{item.label}</div>
        <div className="an-kpi-v mono">{item.value}</div>
        <div className={`an-kpi-d mono ${item.up ? 'up' : 'dn'}`}>
          {item.up ? <ArrowUp size={10} weight="bold" /> : <ArrowDown size={10} weight="bold" />}
          {item.delta}
        </div>
      </div>
    </div>
  );
}

function KpiSkeleton() {
  return (
    <div className="an-kpis">
      {[0, 1, 2, 3].map((i) => (
        <div key={i} className="an-kpi">
          <div className="an-kpi-inner" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <Skeleton height={11} width="60%" />
            <Skeleton height={32} width="45%" />
            <Skeleton height={11} width="35%" />
          </div>
        </div>
      ))}
    </div>
  );
}

// ─── Line chart (SVG) ────────────────────────────────────────────────────────

function buildPath(data: number[], W: number, H: number, pad: number, maxV: number): string {
  return data
    .map((v, i) => {
      const x = pad + (i * (W - pad * 2)) / (data.length - 1);
      const y = H - pad - (v / maxV) * (H - pad * 2);
      return `${i === 0 ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`;
    })
    .join(' ');
}

function buildArea(data: number[], W: number, H: number, pad: number, maxV: number): string {
  return `${buildPath(data, W, H, pad, maxV)} L${(W - pad).toFixed(1)} ${H - pad} L${pad} ${H - pad} Z`;
}

function LineChart({ sent, replied }: { sent: number[]; replied: number[] }) {
  const svgRef = useRef<SVGSVGElement>(null);
  const W = 600;
  const H = 210;
  const pad = 18;
  const maxV = Math.max(...sent, 10);

  const sentPath = buildPath(sent, W, H, pad, maxV);
  const replPath = buildPath(replied, W, H, pad, maxV);
  const sentArea = buildArea(sent, W, H, pad, maxV);
  const replArea = buildArea(replied, W, H, pad, maxV);

  useEffect(() => {
    if (!svgRef.current) return;
    const lines = svgRef.current.querySelectorAll<SVGPathElement>('.an-ln');
    lines.forEach((p) => {
      const L = p.getTotalLength();
      p.style.strokeDasharray = String(L);
      p.style.strokeDashoffset = String(L);
      p.animate(
        [{ strokeDashoffset: L }, { strokeDashoffset: 0 }],
        { duration: 1500, easing: 'cubic-bezier(.32,.72,0,1)', fill: 'forwards' },
      );
    });
  }, []);

  return (
    <svg
      ref={svgRef}
      viewBox={`0 0 ${W} ${H}`}
      width="100%"
      height="210"
      role="img"
      aria-label="Динамика откликов и ответов"
    >
      <defs>
        <linearGradient id="an-g1" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="var(--accent)" stopOpacity=".28" />
          <stop offset="1" stopColor="var(--accent)" stopOpacity="0" />
        </linearGradient>
        <linearGradient id="an-g2" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="var(--ok)" stopOpacity=".22" />
          <stop offset="1" stopColor="var(--ok)" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={sentArea} fill="url(#an-g1)" />
      <path d={replArea} fill="url(#an-g2)" />
      <path d={sentPath} fill="none" stroke="var(--accent)" strokeWidth="2.5" strokeLinecap="round" className="an-ln" />
      <path d={replPath} fill="none" stroke="var(--ok)" strokeWidth="2.5" strokeLinecap="round" className="an-ln" />
    </svg>
  );
}

// ─── Donut chart (SVG) ───────────────────────────────────────────────────────

function DonutChart({ data }: { data: typeof MOCK_MOCK_leadSources; total: number }) {
  const R = 46;
  const C = 2 * Math.PI * R;
  let offset = 0;

  const leadsTotal = data.reduce((s, d) => s + d.pct, 0);

  return (
    <svg viewBox="0 0 120 120" width="128" height="128" role="img" aria-label="Источники лидов">
      <circle cx="60" cy="60" r={R} fill="none" stroke="var(--surface2)" strokeWidth="13" />
      {data.map((d, i) => {
        const len = C * (d.pct / leadsTotal);
        const el = (
          <circle
            key={i}
            cx="60"
            cy="60"
            r={R}
            fill="none"
            stroke={d.color}
            strokeWidth="13"
            strokeLinecap="round"
            strokeDasharray={`${len} ${C}`}
            strokeDashoffset={-offset}
            transform="rotate(-90 60 60)"
            style={{ opacity: 0, animation: `an-da .8s ${i * 0.13}s forwards` }}
          />
        );
        offset += len;
        return el;
      })}
      <text x="60" y="57" textAnchor="middle" fontFamily="Geist" fontSize="20" fontWeight="600" fill="var(--ink)">38</text>
      <text x="60" y="72" textAnchor="middle" fontFamily="Geist Mono" fontSize="8.5" fill="var(--muted)">лидов</text>
    </svg>
  );
}

// ─── Platform bars ───────────────────────────────────────────────────────────

function PlatformBars({ data }: { data: { source: string; rate: number }[] }) {
  return (
    <div style={{ marginTop: 6 }}>
      {data.map((p) => (
        <div key={p.source} className="an-pf">
          <span className="an-pn">{p.source}</span>
          <div className="an-pt">
            <div className="an-pfl" style={{ width: `${p.rate}%` }}>{p.rate}%</div>
          </div>
        </div>
      ))}
    </div>
  );
}

// ─── Funnel bars ─────────────────────────────────────────────────────────────

const FUNNEL_STAGE_LABELS: Record<string, string> = {
  sent: 'отправлено',
  viewed: 'просмотрено',
  replied: 'ответы',
  invited: 'приглашения',
  rejected: 'офферы',
};

// MOCK-MOCK: fallback funnel data when GET /api/v1/analytics/me/funnel returns null
const MOCK_MOCK_funnel: FunnelStage[] = [
  { stage: 'sent', count: 214, conversion_from_prev: 100 },
  { stage: 'viewed', count: 158, conversion_from_prev: 74 },
  { stage: 'replied', count: 91, conversion_from_prev: 57 },
  { stage: 'invited', count: 38, conversion_from_prev: 42 },
  { stage: 'rejected', count: 5, conversion_from_prev: 13 },
];

function FunnelBars({ stages }: { stages: FunnelStage[] }) {
  const maxCount = Math.max(...stages.map((s) => s.count), 1);
  return (
    <div style={{ marginTop: 8 }}>
      {stages.map((s, i) => {
        const widthPct = Math.round((s.count / maxCount) * 100);
        const label = FUNNEL_STAGE_LABELS[s.stage] ?? s.stage;
        return (
          <div key={s.stage} className="an-fr">
            <span className="an-fl">{label}</span>
            <div
              className="an-fb"
              style={{ width: `${widthPct}%`, animationDelay: `${i * 0.1}s` }}
            >
              {s.count}
            </div>
          </div>
        );
      })}
    </div>
  );
}

// ─── Root export ─────────────────────────────────────────────────────────────

export function AnalyticsPage() {
  const [period, setPeriod] = useState('month');

  const { data: overview, isLoading: loadingOverview } = useAnalyticsOverview(period);
  const { data: funnelData, isLoading: loadingFunnel } = useAnalyticsFunnel(period);

  // Map overview to KPI display items. Use API data when available; MOCK-MOCK otherwise.
  // MOCK-MOCK: KPI values - replace with real data from GET /api/v1/analytics/me/overview
  const kpis: KpiItem[] = overview?.data
    ? [
        { label: 'Откликов', value: overview.data.sent ?? 0, delta: '+18%', up: true },
        { label: 'Response-rate', value: `${overview.data.conversion_sent_replied ?? 0}%`, delta: '+6 п.п.', up: true },
        { label: 'Лидов', value: overview.data.invited ?? 0, delta: '+9 новых', up: true },
        { label: 'Ср. матч-скор', value: overview.data.avg_match_score ?? 0, delta: '-2', up: false },
      ]
    : [
        // MOCK-MOCK: fallback KPIs
        { label: 'Откликов', value: 214, delta: '+18%', up: true },
        { label: 'Response-rate', value: '42%', delta: '+6 п.п.', up: true },
        { label: 'Лидов', value: 38, delta: '+9 новых', up: true },
        { label: 'Ср. матч-скор', value: 81, delta: '-2', up: false },
      ];

  const funnelStages = funnelData?.data ?? MOCK_MOCK_funnel;

  return (
    <>
      <PageHeader
        crumb="Профиль"
        title="Аналитика"
        actions={
          <div className="an-seg">
            {PERIODS.map((p) => (
              <button
                key={p.id}
                className={period === p.id ? 'on' : ''}
                onClick={() => setPeriod(p.id)}
              >
                {p.label}
              </button>
            ))}
          </div>
        }
      />

      {/* KPI row */}
      {loadingOverview ? (
        <KpiSkeleton />
      ) : (
        <div className="an-kpis">
          {kpis.map((k, i) => (
            <KpiCard key={k.label} item={k} delay={i * 50} />
          ))}
        </div>
      )}

      {/* Row 1: line chart + lead sources donut */}
      <div className="an-grid" style={{ marginBottom: 18 }}>
        <Card>
          <div style={{ padding: '22px 24px' }}>
            <h2 style={{ fontFamily: "'Bricolage Grotesque', Geist, sans-serif", fontWeight: 600, fontSize: 17 }}>
              Динамика откликов и ответов
            </h2>
            <div className="an-sub">последние 30 дней</div>
            {/* MOCK-MOCK: timeseries data - replace with GET /api/v1/analytics/me/timeseries */}
            <LineChart sent={MOCK_MOCK_sent} replied={MOCK_MOCK_replied} />
            <div className="an-legend">
              <span><i className="an-d2" style={{ background: 'var(--accent)' }} />отправлено</span>
              <span><i className="an-d2" style={{ background: 'var(--ok)' }} />ответы</span>
            </div>
          </div>
        </Card>

        <Card>
          <div style={{ padding: '22px 24px' }}>
            <h2 style={{ fontFamily: "'Bricolage Grotesque', Geist, sans-serif", fontWeight: 600, fontSize: 17 }}>
              Источники лидов
            </h2>
            <div className="an-sub">по платформам</div>
            {/* MOCK-MOCK: lead source breakdown - replace with GET /api/v1/analytics/me/by-platform */}
            <div className="an-donut">
              <DonutChart data={MOCK_MOCK_leadSources} total={38} />
              <div style={{ flex: 1 }}>
                {MOCK_MOCK_leadSources.map((d) => (
                  <div key={d.label} className="an-dl">
                    <span>
                      <i className="an-d2" style={{ background: d.color, display: 'inline-block', marginRight: 8 }} />
                      {d.label}
                    </span>
                    <b className="mono">{d.pct}%</b>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </Card>
      </div>

      {/* Row 2: platform effectiveness + funnel */}
      <div className="an-grid">
        <Card>
          <div style={{ padding: '22px 24px' }}>
            <h2 style={{ fontFamily: "'Bricolage Grotesque', Geist, sans-serif", fontWeight: 600, fontSize: 17 }}>
              Эффективность платформ
            </h2>
            <div className="an-sub">response-rate по источнику</div>
            {/* MOCK-MOCK: platform effectiveness - replace with GET /api/v1/analytics/me/by-platform */}
            <PlatformBars data={MOCK_MOCK_platforms} />
          </div>
        </Card>

        <Card>
          <div style={{ padding: '22px 24px' }}>
            <h2 style={{ fontFamily: "'Bricolage Grotesque', Geist, sans-serif", fontWeight: 600, fontSize: 17 }}>
              Воронка
            </h2>
            <div className="an-sub">конверсия по этапам</div>
            {loadingFunnel ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 8 }}>
                {[0, 1, 2, 3, 4].map((i) => <Skeleton key={i} height={32} width={`${100 - i * 15}%`} />)}
              </div>
            ) : (
              <FunnelBars stages={funnelStages} />
            )}
          </div>
        </Card>
      </div>
    </>
  );
}
