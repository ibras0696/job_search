import { test, expect } from '@playwright/test';

// Autopilot must show real data only: sources from GET /sources, candidates from
// the live POST /search, and no fabricated "12/30 sent" or platform-percentage
// numbers. The search is genuinely wired, so when the external source has no
// credentials it surfaces an honest message instead of fake results.
const EMAIL = process.env.E2E_EMAIL ?? 'admin@admin.com';
const PASSWORD = process.env.E2E_PASSWORD ?? 'admin';

async function login(page: import('@playwright/test').Page) {
  await page.goto('/auth');
  await page.getByPlaceholder('you@example.com').fill(EMAIL);
  await page.getByPlaceholder('••••••••').first().fill(PASSWORD);
  await page.getByRole('button', { name: 'Войти' }).click();
  await page.waitForURL((u) => !u.pathname.endsWith('/auth'), { timeout: 15000 });
}

test('autopilot is backed by real sources and search, with no faked numbers', async ({ page }) => {
  await login(page);
  await page.goto('/autopilot');

  // Sources come from the backend catalog (hh), not the old fake list.
  await expect(page.locator('.src-row')).toContainText('hh');
  // None of the fabricated figures from the mock version survive.
  const body = page.locator('body');
  await expect(body).not.toContainText('SuperJob');
  await expect(body).not.toContainText('12 из 30');
  await expect(body).not.toContainText('34%');

  // The candidate finder hits the real /search endpoint. In this env the source
  // has no credentials, so we expect either scored results or an honest notice.
  await page.getByRole('button', { name: 'Подобрать вакансии' }).click();
  await expect(
    page.locator('.preview-card .cand').first().or(page.getByText(/Площадка пока недоступна|AI-ключ|ничего не найдено/)),
  ).toBeVisible({ timeout: 15000 });
});

test('autopilot settings persist across reloads (client store)', async ({ page }) => {
  await login(page);
  await page.goto('/autopilot');
  const role = page.getByPlaceholder('напр. Backend Engineer');
  await role.fill('Data Engineer');
  await page.getByRole('button', { name: 'Сохранить настройки' }).click();
  await expect(page.getByText('Сохранено')).toBeVisible();
  await page.reload();
  await expect(page.getByPlaceholder('напр. Backend Engineer')).toHaveValue('Data Engineer');
});
