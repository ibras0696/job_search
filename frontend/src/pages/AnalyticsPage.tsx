import { useRef, useEffect, useState } from 'react';
import {
  ArrowUp,
  ArrowDown,
} from '@phosphor-icons/react';
import { PageHeader } from '@/components/PageHeader';
import { Card, Skeleton } from '@/components/ui';
import {
  useAnalyticsOverview,
  useAnalyticsFunnel,
  useAnalyticsTimeseries,
  useAnalyticsByPlatform,
} from '@/lib/hooks/useAnalytics';
import type { FunnelStage, PlatformStat } from '@/lib/api/analytics';

// AnalyticsPage - все данные реальные.
// GET /analytics/overview, /analytics/funnel, /analytics/timeseries, /analytics/by-platform

const DONUT_COLORS = ['var(--accent)', 'var(--ok)', 'var(--accent2)', 'var(--surface2)'];

const DAYS_OPTIONS: { label: string; value: number }[] = [
  { label: '7 дн', value: 7 },
  { label: '30 дн', value: 30 },
  { label: '90 дн', value: 90 },
];

// ─── KPI cards ───────────────────────────────────────────────────────────────

interface KpiItem {
  label: string;
  value: string | number;
  delta: string;
  // true = up arrow, false = down arrow, null = no real trend (neutral label).
  up: boolean | null;
}

function KpiCard({ item, delay = 0 }: { item: KpiItem; delay?: number }) {
  const trendClass = item.up === null ? 'nt' : item.up ? 'up' : 'dn';
  return (
    <div className="an-kpi" style={{ animationDelay: `${delay}ms` }}>
      <div className="an-kpi-inner">
        <div className="an-kpi-l">{item.label}</div>
        <div className="an-kpi-v mono">{item.value}</div>
        <div className={`an-kpi-d mono ${trendClass}`}>
          {item.up === true && <ArrowUp size={10} weight="bold" />}
          {item.up === false && <ArrowDown size={10} weight="bold" />}
          {item.delta}
        </div>
      </div>
    </div>
  );
}

// Format a fractional delta (0.25 -> "+25% за 30 дн") for the trend line. A flat
// zero with no prior activity reads as neutral ("за 30 дн") rather than a fake +0%.
function formatDelta(delta: number): { text: string; up: boolean | null } {
  if (!Number.isFinite(delta) || delta === 0) return { text: 'за 30 дн', up: null };
  const pct = Math.round(delta * 100);
  return { text: `${pct > 0 ? '+' : ''}${pct}% за 30 дн`, up: delta > 0 };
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
  if (data.length < 2) return '';
  return data
    .map((v, i) => {
      const x = pad + (i * (W - pad * 2)) / (data.length - 1);
      const y = H - pad - (v / maxV) * (H - pad * 2);
      return `${i === 0 ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`;
    })
    .join(' ');
}

function buildArea(data: number[], W: number, H: number, pad: number, maxV: number): string {
  if (data.length < 2) return '';
  return `${buildPath(data, W, H, pad, maxV)} L${(W - pad).toFixed(1)} ${H - pad} L${pad} ${H - pad} Z`;
}

function LineChart({ sent, replied }: { sent: number[]; replied: number[] }) {
  const svgRef = useRef<SVGSVGElement>(null);
  const W = 600;
  const H = 210;
  const pad = 18;
  const maxV = Math.max(...sent, ...replied, 10);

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
  }, [sent, replied]);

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
      {sentArea && <path d={sentArea} fill="url(#an-g1)" />}
      {replArea && <path d={replArea} fill="url(#an-g2)" />}
      {sentPath && <path d={sentPath} fill="none" stroke="var(--accent)" strokeWidth="2.5" strokeLinecap="round" className="an-ln" />}
      {replPath && <path d={replPath} fill="none" stroke="var(--ok)" strokeWidth="2.5" strokeLinecap="round" className="an-ln" />}
    </svg>
  );
}

// ─── Donut chart (SVG) ───────────────────────────────────────────────────────

interface DonutSegment {
  label: string;
  pct: number;
  color: string;
}

function DonutChart({ data, total }: { data: DonutSegment[]; total: number }) {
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
      <text x="60" y="57" textAnchor="middle" fontFamily="Geist" fontSize="20" fontWeight="600" fill="var(--ink)">{total > 0 ? total : '-'}</text>
      <text x="60" y="72" textAnchor="middle" fontFamily="Geist Mono" fontSize="8.5" fill="var(--muted)">лидов</text>
    </svg>
  );
}

// ─── Platform bars ────────────────────────────────────────────────────────────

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
  sent: 'Отправлен',
  viewed: 'Просмотрен',
  replied: 'Ответили',
  invited: 'Приглашен',
  rejected: 'Отказ',
  failed: 'Ошибка',
  draft: 'Черновик',
};

function FunnelBars({ stages }: { stages: FunnelStage[] }) {
  if (stages.length === 0) {
    return (
      <div style={{ padding: '24px 0', color: 'var(--muted)', fontSize: 13, textAlign: 'center' }}>
        Нет откликов - начните откликаться, чтобы увидеть воронку.
      </div>
    );
  }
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

// ─── Days filter ─────────────────────────────────────────────────────────────

function DaysFilter({ value, onChange }: { value: number; onChange: (d: number) => void }) {
  return (
    <div style={{ display: 'flex', gap: 4 }}>
      {DAYS_OPTIONS.map((opt) => (
        <button
          key={opt.value}
          onClick={() => onChange(opt.value)}
          style={{
            padding: '2px 10px',
            borderRadius: 6,
            border: '1px solid var(--border)',
            background: value === opt.value ? 'var(--accent)' : 'transparent',
            color: value === opt.value ? '#fff' : 'var(--muted)',
            fontSize: 12,
            fontFamily: 'Geist Mono, monospace',
            cursor: 'pointer',
            transition: 'background .15s, color .15s',
          }}
        >
          {opt.label}
        </button>
      ))}
    </div>
  );
}

// ─── Root export ─────────────────────────────────────────────────────────────

export function AnalyticsPage() {
  const [days, setDays] = useState(30);

  const { data: overviewEnv, isLoading: loadingOverview } = useAnalyticsOverview();
  const { data: funnelEnv, isLoading: loadingFunnel } = useAnalyticsFunnel();
  const { data: timeseriesEnv, isLoading: loadingTimeseries } = useAnalyticsTimeseries(days);
  const { data: byPlatformEnv, isLoading: loadingByPlatform } = useAnalyticsByPlatform();

  const overview = overviewEnv?.data;
  const funnelData = funnelEnv?.data;
  const timeseries = timeseriesEnv?.data;
  const byPlatform = byPlatformEnv?.data;

  const applicationsTrend = formatDelta(overview?.applications_delta ?? 0);
  const responsesTrend = formatDelta(overview?.responses_delta ?? 0);

  const kpis: KpiItem[] = overview
    ? [
        { label: 'Отклики', value: overview.total_applications, delta: applicationsTrend.text, up: applicationsTrend.up },
        { label: 'Ответы работодателей', value: `${Math.round(overview.response_rate * 100)}%`, delta: 'от отправленных', up: null },
        { label: 'Получено ответов', value: overview.responses, delta: responsesTrend.text, up: responsesTrend.up },
        { label: 'Активных поисков', value: overview.active_searches, delta: 'резюме в работе', up: null },
      ]
    : [
        { label: 'Отклики', value: 0, delta: 'загрузка', up: null },
        { label: 'Ответы работодателей', value: '0%', delta: 'загрузка', up: null },
        { label: 'Получено ответов', value: 0, delta: 'загрузка', up: null },
        { label: 'Активных поисков', value: 0, delta: 'загрузка', up: null },
      ];

  const funnelStages = funnelData?.stages ?? [];

  const platforms: PlatformStat[] = byPlatform?.platforms ?? [];
  const donutData: DonutSegment[] = platforms.map((p, i) => ({
    label: p.source,
    pct: p.total,
    color: DONUT_COLORS[i % DONUT_COLORS.length],
  }));
  const donutTotal = platforms.reduce((s, p) => s + p.total, 0);

  const platformBars = platforms.map((p) => ({
    source: p.source,
    rate: Math.round(p.reply_rate * 100),
  }));

  return (
    <>
      <PageHeader
        crumb="Аналитика"
        title="Аналитика"
        actions={null}
      />

      {loadingOverview ? (
        <KpiSkeleton />
      ) : (
        <div className="an-kpis">
          {kpis.map((k, i) => (
            <KpiCard key={k.label} item={k} delay={i * 50} />
          ))}
        </div>
      )}

      {/* Ряд 1: тренд + источники лидов */}
      <div className="an-grid" style={{ marginBottom: 18 }}>
        <Card>
          <div style={{ padding: '22px 24px' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 4 }}>
              <h2 style={{ fontFamily: "'Bricolage Grotesque', Geist, sans-serif", fontWeight: 600, fontSize: 17, margin: 0 }}>
                Динамика откликов
              </h2>
              <DaysFilter value={days} onChange={setDays} />
            </div>
            <div className="an-sub">отклики и ответы по дням</div>
            {loadingTimeseries ? (
              <Skeleton height={210} width="100%" />
            ) : (
              <LineChart
                sent={timeseries?.points?.map((p) => p.sent) ?? []}
                replied={timeseries?.points?.map((p) => p.replied) ?? []}
              />
            )}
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
            <div className="an-sub">по площадкам</div>
            {loadingByPlatform ? (
              <div style={{ display: 'flex', alignItems: 'center', gap: 20, marginTop: 12 }}>
                <Skeleton height={128} width={128} />
                <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 10 }}>
                  {[0, 1, 2, 3].map((i) => <Skeleton key={i} height={16} width={`${80 - i * 10}%`} />)}
                </div>
              </div>
            ) : donutData.length === 0 ? (
              <div style={{ padding: '24px 0', color: 'var(--muted)', fontSize: 13, textAlign: 'center' }}>
                Нет данных
              </div>
            ) : (
              <div className="an-donut">
                <DonutChart data={donutData} total={donutTotal} />
                <div style={{ flex: 1 }}>
                  {donutData.map((d) => (
                    <div key={d.label} className="an-dl">
                      <span>
                        <i className="an-d2" style={{ background: d.color, display: 'inline-block', marginRight: 8 }} />
                        {d.label}
                      </span>
                      <b className="mono">{d.pct}</b>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </Card>
      </div>

      {/* Ряд 2: эффективность площадок + воронка */}
      <div className="an-grid">
        <Card>
          <div style={{ padding: '22px 24px' }}>
            <h2 style={{ fontFamily: "'Bricolage Grotesque', Geist, sans-serif", fontWeight: 600, fontSize: 17 }}>
              Эффективность площадок
            </h2>
            <div className="an-sub">% ответов по площадкам</div>
            {loadingByPlatform ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 8 }}>
                {[0, 1, 2, 3].map((i) => <Skeleton key={i} height={32} width={`${100 - i * 15}%`} />)}
              </div>
            ) : platformBars.length === 0 ? (
              <div style={{ padding: '24px 0', color: 'var(--muted)', fontSize: 13, textAlign: 'center' }}>
                Нет данных
              </div>
            ) : (
              <PlatformBars data={platformBars} />
            )}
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
