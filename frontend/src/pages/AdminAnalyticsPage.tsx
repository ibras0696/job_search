import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Аналитика. The real screen is built 1:1 from
// design/app/admin.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function AdminAnalyticsPage() {
  return (
    <>
      <PageHeader crumb="Суперадмин" title="Аналитика" sub="пользователи, лиды, платформы" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/admin.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
