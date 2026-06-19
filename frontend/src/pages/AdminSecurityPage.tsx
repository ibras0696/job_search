import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Безопасность и аудит. The real screen is built 1:1 from
// design/app/admin-security.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function AdminSecurityPage() {
  return (
    <>
      <PageHeader crumb="Суперадмин" title="Безопасность и аудит" sub="журнал и подозрительная активность" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/admin-security.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
