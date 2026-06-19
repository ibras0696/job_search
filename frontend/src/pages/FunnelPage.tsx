import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Воронка. The real screen is built 1:1 from
// design/app/funnel.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function FunnelPage() {
  return (
    <>
      <PageHeader crumb="Работа" title="Воронка" sub="канбан статусов откликов" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/funnel.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
