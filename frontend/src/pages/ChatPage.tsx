import { PageHeader } from '@/components/PageHeader';
import { Card, CardBody, Empty } from '@/components/ui';

// Sprint-0 placeholder for AI-ассистент. The real screen is built 1:1 from
// design/app/chat.html in its owning sprint (TZ §22). Any sample data must
// be marked MOCK-MOCK (TZ §23).

export function ChatPage() {
  return (
    <>
      <PageHeader crumb="Работа" title="AI-ассистент" sub="подбор под резюме, действия" />
      <Card>
        <CardBody>
          <Empty
            title="Экран в разработке"
            description="Каркас готов. Контент переносится из design/app/chat.html."
          />
        </CardBody>
      </Card>
    </>
  );
}
