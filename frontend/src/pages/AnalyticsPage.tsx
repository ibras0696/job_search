import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Аналитика. The real screen is built 1:1 from
// design/app/analytics.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function AnalyticsPage() {
  return (
    <>
      <PageHeader crumb="Профиль" title="Аналитика" sub="KPI, графики, воронка" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/analytics.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
