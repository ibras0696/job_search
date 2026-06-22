import { test, expect } from '@playwright/test';

// The dashboard must show only real, backend-backed panels: no fabricated
// platform percentages, real funnel-stage breakdown, and a working CSV export.
const EMAIL = process.env.E2E_EMAIL ?? 'admin@admin.com';
const PASSWORD = process.env.E2E_PASSWORD ?? 'admin';

async function login(page: import('@playwright/test').Page) {
  await page.goto('/auth');
  await page.getByPlaceholder('you@example.com').fill(EMAIL);
  await page.getByPlaceholder('••••••••').first().fill(PASSWORD);
  await page.getByRole('button', { name: 'Войти' }).click();
  await page.waitForURL((u) => !u.pathname.endsWith('/auth'), { timeout: 15000 });
}

test('dashboard shows real panels, no faked platform stats', async ({ page }) => {
  await login(page);
  await page.goto('/dashboard');

  // Real funnel-stage breakdown replaced the faked "platform effectiveness".
  await expect(page.getByText('Этапы откликов')).toBeVisible();
  await expect(page.getByText('Статусы откликов')).toBeVisible();
  // The old fabricated platform rows must be gone.
  await expect(page.locator('body')).not.toContainText('hh.ru');
  await expect(page.locator('body')).not.toContainText('SuperJob');
});

test('export downloads a CSV built from live stats', async ({ page }) => {
  await login(page);
  await page.goto('/dashboard');
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: 'Скачать отчёт' }).click(),
  ]);
  expect(download.suggestedFilename()).toMatch(/jobpilot-report-\d{4}-\d{2}-\d{2}\.csv/);
});
