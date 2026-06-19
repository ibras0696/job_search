import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Источники и ключи. The real screen is built 1:1 from
// design/app/sources.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function SourcesPage() {
  return (
    <>
      <PageHeader crumb="Профиль" title="Источники и ключи" sub="подключения площадок и AI" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/sources.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
