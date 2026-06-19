import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Резюме. The real screen is built 1:1 from
// design/app/resumes.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function ResumesPage() {
  return (
    <>
      <PageHeader crumb="Профиль" title="Резюме" sub="редактор, шаблоны, ATS-чек, PDF" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/resumes.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
