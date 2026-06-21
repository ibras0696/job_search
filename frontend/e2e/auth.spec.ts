import { test, expect } from '@playwright/test';

// The seeded account is an active superadmin (admin@admin.com / admin).
const EMAIL = process.env.E2E_EMAIL ?? 'admin@admin.com';
const PASSWORD = process.env.E2E_PASSWORD ?? 'admin';
// Superadmins land in the admin area; seekers would land on /dashboard.
const LANDING = /\/admin\/moderation$/;

async function login(page: import('@playwright/test').Page) {
  await page.goto('/auth');
  await page.getByPlaceholder('you@example.com').fill(EMAIL);
  await page.getByPlaceholder('••••••••').first().fill(PASSWORD);
  await page.getByRole('button', { name: 'Войти' }).click();
  await expect(page).toHaveURL(LANDING);
}

test('unauthenticated app route redirects to /auth', async ({ page }) => {
  await page.goto('/dashboard');
  await expect(page).toHaveURL(/\/auth$/);
});

test('superadmin login lands in the admin area and shows the real user', async ({ page }) => {
  await login(page);
  // Sidebar shows the authenticated user (was "Гость MOCK" before wiring).
  await expect(page.locator('.sfoot')).toContainText('Admin');
  await expect(page.locator('.sfoot')).not.toContainText('MOCK');
  // The admin nav group is present for superadmins.
  await expect(page.locator('.snav')).toContainText('Администрирование');
});

test('session survives a reload (GET /auth/me bootstrap)', async ({ page }) => {
  await login(page);
  await page.reload();
  // Must NOT bounce back to /auth after refresh.
  await expect(page).toHaveURL(LANDING);
  await expect(page.locator('.sfoot')).toContainText('Admin');
});
