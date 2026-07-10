import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Card, Skeleton } from '@/components/ui';
import { useApplicationDetail, useTransitionApplication } from '@/lib/hooks/useApplication';
import type { ApplicationStage } from '@/lib/api/applications';

// ApplicationPage - wired to real backend per API_CONTRACT.md.
// Data: GET /applications/{id} -> {id, resume_id, vacancy_ref, cover_letter, stage, external_ref}
// Transition: POST /applications/{id}/transition {target}
// NOTE: The real API does NOT return nested vacancy, events, messages, or followup_attempts.
//       Those sections show what the real fields contain, with placeholders where data doesn't exist.

// ─── Icon components ──────────────────────────────────────────────────────────

function IconSent() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" style={{ width: 13, height: 13 }}>
      <path d="M22 2 11 13M22 2l-7 20-4-9-9-4 20-7Z" />
    </svg>
  );
}

function IconEmail() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 17, height: 17 }}>
      <path d="M4 6h16v12H4z" />
      <path d="M4 7l8 6 8-6" />
    </svg>
  );
}

function IconChevLeft() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 14, height: 14 }}>
      <path d="M15 6l-6 6 6 6" />
    </svg>
  );
}

function IconLink() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ width: 14, height: 14 }}>
      <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71" />
      <path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71" />
    </svg>
  );
}

// ─── Stage badge ──────────────────────────────────────────────────────────────

const STAGE_LABELS: Record<ApplicationStage, string> = {
  draft: 'Draft',
  sent: 'Sent',
  viewed: 'Viewed',
  replied: 'Replied',
  invited: 'Invited',
  rejected: 'Rejected',
  failed: 'Failed',
};

const STAGE_BADGE: Record<ApplicationStage, string> = {
  draft: 'badge-faint',
  sent: 'badge-blue',
  viewed: 'badge-faint',
  replied: 'badge-blue',
  invited: 'badge-green',
  rejected: 'badge-red',
  failed: 'badge-red',
};

function StageBadge({ stage }: { stage: ApplicationStage }) {
  return (
    <span className={`badge ${STAGE_BADGE[stage]}`}>
      {STAGE_LABELS[stage]}
    </span>
  );
}

// ─── Transition panel ─────────────────────────────────────────────────────────

const NEXT_STAGE: Partial<Record<ApplicationStage, ApplicationStage>> = {
  draft: 'sent',
  sent: 'viewed',
  viewed: 'replied',
  replied: 'invited',
};

const PREV_STAGE: Partial<Record<ApplicationStage, ApplicationStage>> = {
  sent: 'draft',
  viewed: 'sent',
  replied: 'viewed',
  invited: 'replied',
};

function TransitionPanel({ appId, stage }: { appId: string; stage: ApplicationStage }) {
  const transition = useTransitionApplication();
  const next = NEXT_STAGE[stage];
  const prev = PREV_STAGE[stage];

  if (!next && !prev) return null;

  return (
    <div style={{ display: 'flex', gap: 8, marginTop: 12 }}>
      {prev && (
        <button
          className="btn btn-ghost btn-sm"
          disabled={transition.isPending}
          onClick={() => transition.mutate({ id: appId, target: prev })}
        >
          Back to {STAGE_LABELS[prev]}
        </button>
      )}
      {next && (
        <button
          className="btn btn-primary btn-sm"
          disabled={transition.isPending}
          onClick={() => transition.mutate({ id: appId, target: next })}
        >
          <IconSent />
          {transition.isPending ? 'Updating...' : `Mark as ${STAGE_LABELS[next]}`}
        </button>
      )}
    </div>
  );
}

// ─── Vacancy link helper ──────────────────────────────────────────────────────

// NB: the prop must NOT be named `ref` - React reserves `ref`, so passing a
// string to it on a function component crashes ("Function components cannot have
// string refs"). It's a plain data prop, so give it a plain name.
function VacancyLink({ vacancyRef }: { vacancyRef: string }) {
  let isUrl = false;
  try {
    new URL(vacancyRef);
    isUrl = true;
  } catch {
    // not a URL
  }

  if (isUrl) {
    return (
      <a
        href={vacancyRef}
        target="_blank"
        rel="noopener noreferrer"
        className="btn btn-ghost btn-sm"
        style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}
      >
        <IconLink />
        Open vacancy
      </a>
    );
  }
  return <span style={{ fontFamily: 'Geist Mono', fontSize: 12 }}>{vacancyRef}</span>;
}

// ─── Empty state (no ID given) ────────────────────────────────────────────────

function EmptyState() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', padding: '64px 24px', gap: 12 }}>
      <svg viewBox="0 0 24 24" fill="none" stroke="var(--muted)" strokeWidth="1.5" style={{ width: 48, height: 48 }}>
        <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
        <polyline points="14 2 14 8 20 8" />
      </svg>
      <p style={{ color: 'var(--muted)', fontSize: 14, textAlign: 'center' }}>
        Select an application from the funnel to view its details.
      </p>
      <Link to="/funnel" className="btn btn-primary btn-sm">Go to Funnel</Link>
    </div>
  );
}

// ─── Root export ──────────────────────────────────────────────────────────────

export function ApplicationPage() {
  const { id } = useParams<{ id?: string }>();
  const { data: appEnv, isLoading } = useApplicationDetail(id ?? null);
  const [reply, setReply] = useState('');

  if (!id) {
    return (
      <div>
        <div style={{ marginBottom: 0 }}>
          <Link className="back" to="/funnel">
            <IconChevLeft />
            Back to Funnel
          </Link>
        </div>
        <Card style={{ marginTop: 24 }}>
          <EmptyState />
        </Card>
      </div>
    );
  }

  // Real payload is at appEnv?.data (envelope: {ok, data, error, meta})
  const application = appEnv?.data;

  // Derive display label from vacancy_ref
  let vacancyLabel = application?.vacancy_ref ?? '';
  let vacancyInitial = 'A';
  try {
    const url = new URL(vacancyLabel);
    const host = url.hostname.replace('www.', '');
    vacancyInitial = host.charAt(0).toUpperCase();
    vacancyLabel = host;
  } catch {
    if (vacancyLabel.length > 60) vacancyLabel = vacancyLabel.slice(0, 60) + '...';
    vacancyInitial = vacancyLabel.charAt(0).toUpperCase() || 'A';
  }

  return (
    <div>
      <div className="top" style={{ marginBottom: 0 }}>
        <div style={{ display: 'flex', alignItems: 'flex-start', gap: 14 }}>
          <div>
            <Link className="back" to="/funnel">
              <IconChevLeft />
              Back to Funnel
            </Link>
          </div>
        </div>
      </div>

      {isLoading ? (
        <div className="app-layout">
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            {[0, 1, 2].map((i) => <Card key={i}><Skeleton height={120} /></Card>)}
          </div>
          <div><Card><Skeleton height={300} /></Card></div>
        </div>
      ) : application === null || application === undefined ? (
        <Card style={{ marginTop: 24 }}>
          <div style={{ padding: 32, textAlign: 'center', color: 'var(--muted)', fontSize: 14 }}>
            Application not found.
          </div>
        </Card>
      ) : (
        <div className="app-layout">
          {/* LEFT column */}
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            {/* Vacancy header */}
            <div className="card ahead">
              <span className="ahead-logo" style={{ background: 'var(--accent)' }}>
                {vacancyInitial}
              </span>
              <div style={{ flex: 1 }}>
                <h1>{vacancyLabel || application.vacancy_ref}</h1>
                <div className="co" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <StageBadge stage={application.stage} />
                  <VacancyLink vacancyRef={application.vacancy_ref} />
                </div>
              </div>
            </div>

            {/* Application details */}
            <div className="card sec-block">
              <h2>
                Application details
              </h2>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
                <tbody>
                  <tr>
                    <td style={{ color: 'var(--muted)', padding: '4px 0', width: 140 }}>ID</td>
                    <td style={{ fontFamily: 'Geist Mono', fontSize: 11 }}>{application.id}</td>
                  </tr>
                  <tr>
                    <td style={{ color: 'var(--muted)', padding: '4px 0' }}>Stage</td>
                    <td><StageBadge stage={application.stage} /></td>
                  </tr>
                  <tr>
                    <td style={{ color: 'var(--muted)', padding: '4px 0' }}>Resume ID</td>
                    <td style={{ fontFamily: 'Geist Mono', fontSize: 11 }}>{application.resume_id}</td>
                  </tr>
                  {application.external_ref && (
                    <tr>
                      <td style={{ color: 'var(--muted)', padding: '4px 0' }}>External ref</td>
                      <td style={{ fontFamily: 'Geist Mono', fontSize: 11 }}>{application.external_ref}</td>
                    </tr>
                  )}
                </tbody>
              </table>
              <TransitionPanel appId={application.id} stage={application.stage} />
            </div>

            {/* Cover letter */}
            {application.cover_letter && (
              <div className="card sec-block">
                <h2>
                  <IconEmail />
                  Cover letter
                </h2>
                <div className="letter" style={{ whiteSpace: 'pre-wrap' }}>
                  {application.cover_letter}
                </div>
              </div>
            )}

            {/* Reply placeholder (no messages endpoint) */}
            <div className="card sec-block">
              <h2>Notes / follow-up</h2>
              <div className="reply-row">
                <textarea
                  className="input"
                  rows={2}
                  placeholder="Add notes about this application..."
                  value={reply}
                  onChange={(e) => setReply(e.target.value)}
                />
              </div>
              <p style={{ fontSize: 12, color: 'var(--muted)', marginTop: 6 }}>
                Messaging history is not available via the current API.
              </p>
            </div>
          </div>

          {/* RIGHT sidebar */}
          <aside className="tl">
            <div className="card tl-card">
              <span className={`status-pill ${STAGE_BADGE[application.stage]}`} style={{ display: 'inline-flex', alignItems: 'center', gap: 6, marginBottom: 12 }}>
                <span className="dot" style={{ background: 'var(--accent)', width: 6, height: 6, borderRadius: '50%', display: 'inline-block' }} />
                {STAGE_LABELS[application.stage]}
              </span>

              {/* Stage timeline built from the stage enum order */}
              <div className="timeline">
                {(['draft', 'sent', 'viewed', 'replied', 'invited'] as ApplicationStage[]).map((stg) => {
                  const stages: ApplicationStage[] = ['draft', 'sent', 'viewed', 'replied', 'invited', 'rejected', 'failed'];
                  const currentIdx = stages.indexOf(application.stage);
                  const stgIdx = stages.indexOf(stg);
                  const isDone = stgIdx < currentIdx;
                  const isCur = stg === application.stage;
                  const cls = isCur ? 'cur' : isDone ? 'done' : 'wait';
                  return (
                    <div key={stg} className={`tev ${cls}`}>
                      <span className="dot">
                        {(isDone || isCur) && (
                          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" style={{ width: 13, height: 13 }}>
                            <path d="M5 12l5 5L20 7" />
                          </svg>
                        )}
                      </span>
                      <div>
                        <div className="tx">{STAGE_LABELS[stg]}</div>
                        <div className="td">{isCur ? 'current stage' : isDone ? 'completed' : 'pending'}</div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}
