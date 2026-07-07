import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { PageHeader } from '@/components/PageHeader';
import { Card, Chip, Score } from '@/components/ui';
import { useMutation } from '@tanstack/react-query';
import { applicationsApi } from '@/lib/api/applications';
import { useGenerateCoverLetter } from '@/lib/hooks/useCoverLetter';
import type { SearchItem } from '@/lib/api/search';

// VacancyPage - there is no standalone GET /vacancy/{id} endpoint; a vacancy is a
// scored search result. SearchPage hands the chosen item over via router state.
// Apply is a visible two-stage process: 1) generate a cover letter via AI and
// let the owner read/edit it, 2) send it through the real apply pipeline
// (POST /applications/apply) with that exact text - never a hidden AI call.

interface VacancyNavState {
  vacancy?: SearchItem;
  resumeId?: string | null;
}

function colorFor(seed: string): string {
  const palette = ['#5b3df5', '#0a7c3f', '#d6001c', '#b6553a', '#1f6feb', '#7d5621'];
  let h = 0;
  for (let i = 0; i < seed.length; i++) h = (h * 31 + seed.charCodeAt(i)) >>> 0;
  return palette[h % palette.length];
}

function EmptyState() {
  return (
    <>
      <PageHeader crumb="Вакансия" title="Вакансия" sub="Открыта из поиска" />
      <Card style={{ padding: 32, textAlign: 'center', color: 'var(--muted)' }}>
        <p>Деталь вакансии открывается из результатов поиска.</p>
        <p style={{ marginTop: 10 }}>
          Перейдите в <Link className="link" to="/search">Поиск вакансий</Link>, найдите подходящую и нажмите
          &laquo;Откликнуться&raquo;.
        </p>
      </Card>
    </>
  );
}

export function VacancyPage() {
  const location = useLocation();
  const state = (location.state ?? {}) as VacancyNavState;
  const vacancy = state.vacancy;
  const resumeId = state.resumeId ?? null;
  const vacancyText = vacancy ? vacancy.reasons.join('. ') || vacancy.title : '';

  // Stage 1: ask the AI to draft a cover letter and let the owner read/edit it
  // before anything is sent - no hidden AI call inside the send itself.
  const [letter, setLetter] = useState<string | null>(null);
  const generateLetter = useGenerateCoverLetter();

  function handleGenerate() {
    if (!vacancy || !resumeId) return;
    generateLetter.mutate(
      { resume_id: resumeId, vacancy_title: vacancy.title, vacancy_text: vacancyText },
      { onSuccess: (result) => setLetter(result.text) },
    );
  }

  // Stage 2: send the exact (possibly edited) letter through the real pipeline.
  const apply = useMutation({
    mutationFn: async () => {
      if (!vacancy || !resumeId) throw new Error('Не выбрано резюме для отклика');
      try {
        const res = await applicationsApi.apply({
          resume_id: resumeId,
          source: vacancy.source,
          vacancy_id: vacancy.external_id,
          vacancy_title: vacancy.title,
          vacancy_text: vacancyText,
          cover_letter: letter,
          auto_apply: false,
        });
        if (!res.data.ok || !res.data.data) throw new Error(res.data.error?.message ?? 'Не удалось отправить отклик');
        return res.data.data;
      } catch (err) {
        // A non-2xx response makes axios throw before the .data.ok check above
        // runs, with a generic "Request failed with status code N" message -
        // pull the real backend reason out of the envelope when present.
        const response = (err as { response?: { data?: { error?: { message?: string } | null } } })?.response;
        const backendMessage = response?.data?.error?.message;
        if (backendMessage) throw new Error(backendMessage);
        throw err;
      }
    },
  });

  if (!vacancy) return <EmptyState />;

  const company = vacancy.company ?? vacancy.source;
  const generateError = generateLetter.error instanceof Error ? generateLetter.error.message : null;
  const errorMessage = apply.error instanceof Error ? apply.error.message : null;

  return (
    <>
      <PageHeader
        crumb="Вакансия"
        title={vacancy.title}
        sub={company}
        actions={
          vacancy.url ? (
            <a className="btn btn-ghost btn-sm" href={vacancy.url} target="_blank" rel="noreferrer">
              Открыть на {vacancy.source}
            </a>
          ) : undefined
        }
      />

      <div style={{ display: 'grid', gap: 16, maxWidth: 760 }}>
        <Card style={{ padding: 20 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
            <span
              style={{ background: colorFor(company), width: 46, height: 46, borderRadius: 12, display: 'grid', placeItems: 'center', color: '#fff', fontWeight: 600 }}
            >
              {(company || vacancy.title).slice(0, 2).toUpperCase()}
            </span>
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 600, fontSize: 18 }}>{vacancy.title}</div>
              <div style={{ color: 'var(--muted)', fontSize: 14 }}>{company} - {vacancy.source}</div>
            </div>
            <Score value={vacancy.score} />
          </div>
        </Card>

        {vacancy.reasons.length > 0 && (
          <Card style={{ padding: 20 }}>
            <h3 style={{ fontSize: 15, marginBottom: 12 }}>Почему подходит (AI-скоринг)</h3>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
              {vacancy.reasons.map((reason, i) => (
                <Chip key={i}>{reason}</Chip>
              ))}
            </div>
          </Card>
        )}

        {apply.isSuccess ? (
          <Card style={{ padding: 20, borderColor: 'var(--ok)' }}>
            <p style={{ color: 'var(--ok)', fontWeight: 600 }}>Отклик отправлен.</p>
            {apply.data.cover_letter && (
              <div style={{ marginTop: 12 }}>
                <div style={{ fontSize: 12.5, color: 'var(--muted)', marginBottom: 6 }}>Отправленное сопроводительное письмо:</div>
                <div style={{ whiteSpace: 'pre-wrap', fontSize: 13.5, background: 'var(--surface2, rgba(255,255,255,.04))', borderRadius: 8, padding: 12 }}>
                  {apply.data.cover_letter}
                </div>
              </div>
            )}
            <p style={{ marginTop: 12, color: 'var(--muted)' }}>
              Отслеживайте его в <Link className="link" to="/funnel">Воронке</Link>.
            </p>
          </Card>
        ) : !resumeId ? (
          <Card style={{ padding: 20 }}>
            <p style={{ color: 'var(--muted)' }}>
              Резюме не передано. Запустите отклик со страницы поиска, выбрав резюме.
            </p>
          </Card>
        ) : letter === null ? (
          // Stage 1 - generate the cover letter, visible before anything is sent.
          <Card style={{ padding: 20 }}>
            <h3 style={{ fontSize: 15, marginBottom: 4 }}>Шаг 1: сопроводительное письмо</h3>
            <p style={{ fontSize: 12.5, color: 'var(--muted)', marginBottom: 12 }}>
              ИИ подготовит текст под резюме и вакансию - вы увидите и сможете отредактировать его перед отправкой.
            </p>
            {generateError && (
              <p style={{ color: 'var(--danger)', marginBottom: 12 }}>{generateError}</p>
            )}
            <button className="btn btn-primary" onClick={handleGenerate} disabled={generateLetter.isPending}>
              {generateLetter.isPending ? 'ИИ готовит письмо...' : 'Подготовить сопроводительное'}
            </button>
          </Card>
        ) : (
          // Stage 2 - review/edit the letter, then send exactly this text.
          <Card style={{ padding: 20 }}>
            <h3 style={{ fontSize: 15, marginBottom: 4 }}>Шаг 2: проверьте и отправьте</h3>
            <p style={{ fontSize: 12.5, color: 'var(--muted)', marginBottom: 12 }}>
              Письмо от ИИ - можно отредактировать перед отправкой на {vacancy.source}.
            </p>
            <textarea
              className="input"
              value={letter}
              onChange={(e) => setLetter(e.target.value)}
              rows={8}
              style={{ width: '100%', resize: 'vertical', fontFamily: 'inherit' }}
              disabled={apply.isPending}
            />
            {errorMessage && (
              <p style={{ color: 'var(--danger)', marginTop: 12 }}>{errorMessage}</p>
            )}
            <div style={{ display: 'flex', gap: 10, marginTop: 12 }}>
              <button className="btn btn-primary" onClick={() => apply.mutate()} disabled={apply.isPending || !letter.trim()}>
                {apply.isPending ? 'Отправка...' : 'Отправить отклик'}
              </button>
              <button className="btn btn-ghost" onClick={handleGenerate} disabled={apply.isPending || generateLetter.isPending}>
                {generateLetter.isPending ? 'Генерирую...' : 'Сгенерировать заново'}
              </button>
            </div>
          </Card>
        )}
      </div>
    </>
  );
}
