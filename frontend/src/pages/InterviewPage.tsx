import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Подготовка к интервью. The real screen is built 1:1 from
// design/app/interview.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function InterviewPage() {
  return (
    <>
      <PageHeader crumb="Работа" title="Подготовка к интервью" sub="тренажёр на базе вакансии" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/interview.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
