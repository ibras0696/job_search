import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for Настройки. The real screen is built 1:1 from
// design/app/settings.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function SettingsPage() {
  return (
    <>
      <PageHeader crumb="Система" title="Настройки" sub="профиль, AI-провайдер, тема" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/settings.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
