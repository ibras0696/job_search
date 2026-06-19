import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Авто-отклики. The real screen is built 1:1 from
// design/app/autopilot.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function AutopilotPage() {
  return (
    <>
      <PageHeader crumb="Работа" title="Авто-отклики" sub="мастер фильтров и лимитов" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/autopilot.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
