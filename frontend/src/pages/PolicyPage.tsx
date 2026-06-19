import { Card, CardBody, CardHead } from '@/components/ui';

// Sprint-0 placeholder for the 152-FZ privacy policy. Built 1:1 from
// design/app/policy.html; content served by GET /compliance/policy (Sprint 3).

export function PolicyPage() {
  return (
    <div className="policy-scaffold" style={{ maxWidth: 760, margin: '40px auto', padding: '0 16px' }}>
      <Card>
        <CardHead title="Политика обработки данных (152-ФЗ)" />
        <CardBody>
          <p style={{ color: 'var(--muted)' }}>
            Каркас страницы готов. Текст политики загружается из GET /compliance/policy.
          </p>
        </CardBody>
      </Card>
    </div>
  );
}
