import { Link, useLocation } from 'react-router-dom';
import { PageHeader } from '@/components/PageHeader';
import { Card, Chip, Score } from '@/components/ui';
import { useMutation } from '@tanstack/react-query';
import { applicationsApi } from '@/lib/api/applications';
import type { SearchItem } from '@/lib/api/search';

// VacancyPage - there is no standalone GET /vacancy/{id} endpoint; a vacancy is a
// scored search result. SearchPage hands the chosen item over via router state.
// The "Откликнуться" action runs the real apply pipeline (POST /applications/apply).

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

  const apply = useMutation({
    mutationFn: async () => {
      if (!vacancy || !resumeId) throw new Error('Не выбрано резюме для отклика');
      const res = await applicationsApi.apply({
        resume_id: resumeId,
        source: vacancy.source,
        vacancy_id: vacancy.external_id,
        vacancy_title: vacancy.title,
        // No full description from search; pass the AI match reasons as context.
        vacancy_text: vacancy.reasons.join('. ') || vacancy.title,
        auto_apply: false,
      });
      if (!res.data.ok || !res.data.data) throw new Error(res.data.error?.message ?? 'Не удалось отправить отклик');
      return res.data.data;
    },
  });

  if (!vacancy) return <EmptyState />;

  const company = vacancy.company ?? vacancy.source;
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
            <p style={{ marginTop: 8, color: 'var(--muted)' }}>
              Отслеживайте его в <Link className="link" to="/funnel">Воронке</Link>.
            </p>
          </Card>
        ) : (
          <Card style={{ padding: 20 }}>
            {!resumeId && (
              <p style={{ color: 'var(--muted)', marginBottom: 12 }}>
                Резюме не передано. Запустите отклик со страницы поиска, выбрав резюме.
              </p>
            )}
            {errorMessage && (
              <p style={{ color: 'var(--danger)', marginBottom: 12 }}>
                {errorMessage}. Нужны согласие на авто-отклик, подключённый источник и AI-ключ.
              </p>
            )}
            <button className="btn btn-primary" onClick={() => apply.mutate()} disabled={apply.isPending || !resumeId}>
              {apply.isPending ? 'Отправка...' : 'Откликнуться'}
            </button>
          </Card>
        )}
      </div>
    </>
  );
}
