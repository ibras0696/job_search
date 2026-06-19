import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Уведомления. The real screen is built 1:1 from
// design/app/notifications.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function NotificationsPage() {
  return (
    <>
      <PageHeader crumb="Система" title="Уведомления" sub="лента событий" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/notifications.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
