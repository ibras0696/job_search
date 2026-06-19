import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Отклик. The real screen is built 1:1 from
// design/app/application.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function ApplicationPage() {
  return (
    <>
      <PageHeader crumb="Работа" title="Отклик" sub="переписка и follow-up" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/application.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
