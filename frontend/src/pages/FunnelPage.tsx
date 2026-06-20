import { useState } from 'react';
import { Link } from 'react-router-dom';
import { PageHeader } from '@/components/PageHeader';
import { Card, Skeleton } from '@/components/ui';
import { useFunnel } from '@/lib/hooks/useFunnel';
import type { ApplicationStatus, ApplicationListItem } from '@/lib/api/applications';

// FunnelPage - 1:1 with design/app/funnel.html (TZ §22).
// Data loaded from GET /api/v1/applications/funnel.

// ─── MOCK-MOCK: funnel data - replace with GET /api/v1/applications/funnel ─────
const MOCK_MOCK_funnel = {
  columns: [
    {
      status: 'sent' as ApplicationStatus,
      count: 44,
      items: [
        {
          id: '1',
          vacancy: { id: 'v1', title: 'Python Developer', company: 'Ozon Tech', company_initials: 'OZ', company_color: '#d6001c', source: 'hh.ru' },
          status: 'sent' as ApplicationStatus,
          sent_at: '16 июн',
          match_score: 71,
          source: 'hh.ru',
        },
        {
          id: '2',
          vacancy: { id: 'v2', title: 'Backend Engineer', company: 'Avito', company_initials: 'AV', company_color: '#0a7c3f', source: 'SJ' },
          status: 'sent' as ApplicationStatus,
          sent_at: '15 июн',
          match_score: 88,
          source: 'SJ',
        },
      ] as ApplicationListItem[],
    },
    {
      status: 'viewed' as ApplicationStatus,
      count: 35,
      items: [
        {
          id: '3',
          vacancy: { id: 'v3', title: 'Senior Backend', company: 'Сбер', company_initials: 'SB', company_color: '#5b3df5', source: 'hh.ru' },
          status: 'viewed' as ApplicationStatus,
          sent_at: '14 июн',
          match_score: 85,
          source: 'hh.ru',
        },
      ] as ApplicationListItem[],
    },
    {
      status: 'replied' as ApplicationStatus,
      count: 35,
      items: [
        {
          id: '4',
          vacancy: { id: 'v4', title: 'Senior Python Dev', company: 'Яндекс', company_initials: 'YD', company_color: '#5b3df5', source: 'hh.ru' },
          status: 'replied' as ApplicationStatus,
          sent_at: '18 июн',
          match_score: 94,
          source: 'hh.ru',
        },
        {
          id: '5',
          vacancy: { id: 'v5', title: 'Python Engineer', company: 'Tinkoff', company_initials: 'TN', company_color: '#ff6a00', source: 'hh.ru' },
          status: 'replied' as ApplicationStatus,
          sent_at: '17 июн',
          match_score: 82,
          source: 'hh.ru',
        },
      ] as ApplicationListItem[],
    },
    {
      status: 'invited' as ApplicationStatus,
      count: 9,
      items: [
        {
          id: '6',
          vacancy: { id: 'v6', title: 'Backend Lead', company: 'VK', company_initials: 'VK', company_color: '#5b3df5', source: 'hh.ru' },
          status: 'invited' as ApplicationStatus,
          sent_at: '19 июн',
          match_score: null,
          source: 'hh.ru',
        },
      ] as ApplicationListItem[],
    },
    {
      status: 'rejected' as ApplicationStatus,
      count: 12,
      items: [] as ApplicationListItem[],
    },
  ],
  totals: { sent: 142, viewed: 98, replied: 44, invited: 9 },
  conversions: { view_rate: 69, reply_rate: 31, invite_rate: 20 },
};

// ─── Column config ────────────────────────────────────────────────────────────

interface ColConfig {
  status: ApplicationStatus;
  label: string;
  dotColor: string;
}

const COL_CONFIGS: ColConfig[] = [
  { status: 'sent', label: 'Отправлено', dotColor: 'var(--accent)' },
  { status: 'viewed', label: 'Просмотрено', dotColor: '#7c8499' },
  { status: 'replied', label: 'Ответили', dotColor: 'var(--accent2)' },
  { status: 'invited', label: 'Приглашение', dotColor: 'var(--ok)' },
  { status: 'rejected', label: 'Отказ', dotColor: 'var(--danger)' },
];

// ─── Match score badge ────────────────────────────────────────────────────────

function ScoreBadge({ score }: { score: number }) {
  const cls = score >= 80 ? 'score-high' : score >= 60 ? 'score-mid' : 'score-low';
  return <span className={`score ${cls}`}>{score}%</span>;
}

// ─── Kanban card ──────────────────────────────────────────────────────────────

function KanbanCard({ item }: { item: ApplicationListItem }) {
  const isLead = item.status === 'replied' || item.status === 'invited';
  const hasInterview = item.status === 'invited';

  return (
    <Link className="kcard" to={`/application/${item.id}`}>
      <div className="kt">
        <span
          className="klogo"
          style={{ background: item.vacancy.company_color }}
        >
          {item.vacancy.company_initials}
        </span>
        <div>
          <div className="ktitle">{item.vacancy.title}</div>
          <div className="kco">{item.vacancy.company}</div>
        </div>
      </div>
      <div className="kfoot">
        {item.match_score !== null && <ScoreBadge score={item.match_score} />}
        {isLead && !hasInterview && (
          <span className="badge badge-blue" style={{ fontSize: 10, padding: '2px 6px' }}>лид</span>
        )}
        {hasInterview && (
          <span className="badge badge-green" style={{ fontSize: 10, padding: '2px 6px' }}>
            <span className="dot" />
            интервью
          </span>
        )}
        {item.source && !isLead && (
          <span className="chip" style={{ fontSize: 10.5, padding: '2px 7px' }}>{item.source}</span>
        )}
        <span className="kdate">{item.sent_at}</span>
      </div>
    </Link>
  );
}

// ─── Empty column ─────────────────────────────────────────────────────────────

function IconX() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round">
      <path d="M18 6 6 18M6 6l12 12" />
    </svg>
  );
}

function ColEmpty({ label }: { label: string }) {
  return (
    <div className="kcol-empty">
      <IconX />
      {label === 'Отказ' ? 'Отказы скрыты\nв свернутом виде' : 'Пусто'}
    </div>
  );
}

// ─── Kanban column ────────────────────────────────────────────────────────────

function KanbanColumn({
  config,
  count,
  items,
}: {
  config: ColConfig;
  count: number;
  items: ApplicationListItem[];
}) {
  return (
    <div className="kcol">
      <div className="kcol-head">
        <span className="dot" style={{ background: config.dotColor }} />
        <span className="nm">{config.label}</span>
        <span className="ct">{count}</span>
      </div>
      <div className="kcol-body">
        {items.length === 0 ? (
          <ColEmpty label={config.label} />
        ) : (
          items.map((item) => <KanbanCard key={item.id} item={item} />)
        )}
      </div>
    </div>
  );
}

// ─── Conversion strip ─────────────────────────────────────────────────────────

interface ConvItem {
  label: string;
  value: number;
  pct: number | null;
}

function ConvStrip({ totals, conversions }: { totals: typeof MOCK_MOCK_funnel.totals; conversions: typeof MOCK_MOCK_funnel.conversions }) {
  const items: ConvItem[] = [
    { label: 'Отправлено', value: totals.sent, pct: null },
    { label: 'Просмотрено', value: totals.viewed, pct: conversions.view_rate },
    { label: 'Ответов', value: totals.replied, pct: conversions.reply_rate },
    { label: 'Приглашений', value: totals.invited, pct: conversions.invite_rate },
  ];

  return (
    <div className="conv-strip">
      {/* MOCK-MOCK: conversion data from GET /api/v1/applications/funnel */}
      {items.map((item, i) => (
        <Card key={item.label} className="conv">
          {i > 0 && <div className="ar">-&gt;</div>}
          <div>
            <div className="cv">{item.value}</div>
            <div className="cl">{item.label}</div>
          </div>
          {item.pct !== null && <span className="pct">{item.pct}%</span>}
        </Card>
      ))}
    </div>
  );
}

// ─── Loading skeleton ─────────────────────────────────────────────────────────

function FunnelSkeleton() {
  return (
    <>
      <div className="conv-strip">
        {[0, 1, 2, 3].map((i) => <Card key={i} className="conv"><Skeleton height={48} /></Card>)}
      </div>
      <div className="kanban">
        {[0, 1, 2, 3, 4].map((i) => (
          <div key={i} className="kcol">
            <div className="kcol-head"><Skeleton height={20} /></div>
            <div className="kcol-body"><Skeleton height={80} /><Skeleton height={80} /></div>
          </div>
        ))}
      </div>
    </>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function FunnelPage() {
  const { data: funnelData, isLoading } = useFunnel();
  const [viewMode, setViewMode] = useState<'kanban' | 'list'>('kanban');
  const [sourceFilter, setSourceFilter] = useState('all');

  // MOCK-MOCK: funnel data from GET /api/v1/applications/funnel
  const funnel = funnelData ?? MOCK_MOCK_funnel;

  const totalSent = funnel.totals.sent;
  const totalReplied = funnel.totals.replied;

  return (
    <>
      <PageHeader
        crumb="Отклики"
        title="Воронка"
        // MOCK-MOCK: totals from GET /api/v1/applications/funnel
        sub={`${totalSent} откликов - ${totalReplied} ответов`}
        actions={
          <>
            <div className="tabs viewtabs">
              <button
                className={`tab${viewMode === 'kanban' ? ' act' : ''}`}
                onClick={() => setViewMode('kanban')}
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                  <rect x="3" y="4" width="5" height="16" rx="1" />
                  <rect x="10" y="4" width="5" height="16" rx="1" />
                  <rect x="17" y="4" width="4" height="16" rx="1" />
                </svg>
                Канбан
              </button>
              <button
                className={`tab${viewMode === 'list' ? ' act' : ''}`}
                onClick={() => setViewMode('list')}
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
                  <path d="M4 6h16M4 12h16M4 18h16" />
                </svg>
                Список
              </button>
            </div>
            {/* MOCK-MOCK: source filter options from GET /api/v1/sources */}
            <select
              className="input"
              style={{ width: 'auto' }}
              value={sourceFilter}
              onChange={(e) => setSourceFilter(e.target.value)}
            >
              <option value="all">Все площадки</option>
              <option value="hh">hh.ru</option>
              <option value="superjob">SuperJob</option>
            </select>
          </>
        }
      />

      {isLoading ? (
        <FunnelSkeleton />
      ) : (
        <>
          {/* Conversion metrics */}
          {/* MOCK-MOCK: conversions from GET /api/v1/applications/funnel */}
          <ConvStrip totals={funnel.totals} conversions={funnel.conversions} />

          {viewMode === 'kanban' ? (
            <div className="kanban" data-mock="MOCK-MOCK">
              {COL_CONFIGS.map((cfg) => {
                const col = funnel.columns.find((c) => c.status === cfg.status);
                return (
                  <KanbanColumn
                    key={cfg.status}
                    config={cfg}
                    count={col?.count ?? 0}
                    items={col?.items ?? []}
                  />
                );
              })}
            </div>
          ) : (
            // List view - simple table of all applications
            <Card>
              <div className="table-wrap" data-mock="MOCK-MOCK">
                <table className="table">
                  <thead>
                    <tr>
                      <th>Вакансия</th>
                      <th>Статус</th>
                      <th>Матч</th>
                      <th>Площадка</th>
                      <th>Дата</th>
                    </tr>
                  </thead>
                  <tbody>
                    {funnel.columns.flatMap((col) =>
                      col.items.map((item) => (
                        <tr key={item.id}>
                          <td>
                            <div className="cell-company">
                              <span className="logo-sq" style={{ background: item.vacancy.company_color, color: '#fff', fontWeight: 700, fontSize: 11 }}>
                                {item.vacancy.company_initials}
                              </span>
                              <div>
                                <Link to={`/application/${item.id}`} style={{ fontWeight: 500 }}>{item.vacancy.title}</Link>
                                <div style={{ fontSize: 12, color: 'var(--muted)' }}>{item.vacancy.company}</div>
                              </div>
                            </div>
                          </td>
                          <td>
                            <StatusBadge status={item.status} />
                          </td>
                          <td>
                            {item.match_score !== null ? <ScoreBadge score={item.match_score} /> : '-'}
                          </td>
                          <td>
                            <span className="chip" style={{ fontSize: 10.5 }}>{item.source}</span>
                          </td>
                          <td style={{ fontFamily: 'Geist Mono', fontSize: 12, color: 'var(--faint)' }}>
                            {item.sent_at}
                          </td>
                        </tr>
                      )),
                    )}
                  </tbody>
                </table>
              </div>
            </Card>
          )}
        </>
      )}
    </>
  );
}

// ─── Status badge helper (list view) ─────────────────────────────────────────

function StatusBadge({ status }: { status: ApplicationStatus }) {
  const map: Record<ApplicationStatus, [string, string]> = {
    draft: ['badge-faint', 'Черновик'],
    sent: ['badge-blue', 'Отправлен'],
    viewed: ['badge-faint', 'Просмотрен'],
    replied: ['badge-blue', 'Ответил'],
    invited: ['badge-green', 'Приглашение'],
    rejected: ['badge-red', 'Отказ'],
    failed: ['badge-red', 'Ошибка'],
  };
  const [cls, label] = map[status] ?? ['badge-faint', status];
  return <span className={`badge ${cls}`}>{label}</span>;
}
