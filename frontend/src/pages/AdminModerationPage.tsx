import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Модерация. The real screen is built 1:1 from
// design/app/admin-moderation.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function AdminModerationPage() {
  return (
    <>
      <PageHeader crumb="Суперадмин" title="Модерация" sub="лента заявок на регистрацию" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/admin-moderation.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
