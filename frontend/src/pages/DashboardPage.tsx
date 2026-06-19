import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Дешборд. The real screen is built 1:1 from
// design/app/dashboard.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function DashboardPage() {
  return (
    <>
      <PageHeader crumb="Обзор" title="Дешборд" sub="сводка откликов и ответов" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/dashboard.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
