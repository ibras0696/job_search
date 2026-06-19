import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Поиск вакансий. The real screen is built 1:1 from
// design/app/search.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function SearchPage() {
  return (
    <>
      <PageHeader crumb="Работа" title="Поиск вакансий" sub="фильтры и результаты по AI-скору" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/search.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
