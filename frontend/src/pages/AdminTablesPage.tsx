import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Таблицы данных. The real screen is built 1:1 from
// design/app/admin-tables.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function AdminTablesPage() {
  return (
    <>
      <PageHeader crumb="Суперадмин" title="Таблицы данных" sub="сущности как в Django admin" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/admin-tables.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
