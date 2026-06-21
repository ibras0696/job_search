import { test, expect } from '@playwright/test';

// The seeded account (see backend seed) is an active superadmin.
const EMAIL = process.env.E2E_EMAIL ?? 'test.user@example.com';
const PASSWORD = process.env.E2E_PASSWORD ?? 'Sup3rSecret!';

async function login(page: import('@playwright/test').Page) {
  await page.goto('/auth');
  await page.getByPlaceholder('you@example.com').fill(EMAIL);
  await page.getByPlaceholder('••••••••').first().fill(PASSWORD);
  await page.getByRole('button', { name: 'Войти' }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
}

test('unauthenticated app route redirects to /auth', async ({ page }) => {
  await page.goto('/dashboard');
  await expect(page).toHaveURL(/\/auth$/);
});

test('login lands on dashboard and shows the real user', async ({ page }) => {
  await login(page);
  // Sidebar shows the authenticated user (was "Гость MOCK" before wiring).
  await expect(page.locator('.sfoot')).toContainText('Test User');
  await expect(page.locator('.sfoot')).not.toContainText('MOCK');
});

test('session survives a reload (GET /auth/me bootstrap)', async ({ page }) => {
  await login(page);
  await page.reload();
  // Must NOT bounce back to /auth after refresh.
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.locator('.sfoot')).toContainText('Test User');
});
