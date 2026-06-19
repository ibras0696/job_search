import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Карточка пользователя. The real screen is built 1:1 from
// design/app/admin-user.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function AdminUserPage() {
  return (
    <>
      <PageHeader crumb="Суперадмин" title="Карточка пользователя" sub="статус, активность, действия" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/admin-user.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
