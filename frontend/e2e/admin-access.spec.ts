import { test, expect } from '@playwright/test';

// A seeker (active, role=seeker) must not reach /admin/*: the nav group is
// hidden, login lands on /dashboard, and a direct URL is bounced to /dashboard.
// (Server-side, /superadmin/* already 403s non-admins - this is the UX guard.)
const SEEKER = { email: 'seeker@test.com', password: 'seeker123' };

async function loginSeeker(page: import('@playwright/test').Page) {
  await page.goto('/auth');
  await page.getByPlaceholder('you@example.com').fill(SEEKER.email);
  await page.getByPlaceholder('••••••••').first().fill(SEEKER.password);
  await page.getByRole('button', { name: 'Войти' }).click();
}

test('seeker lands on dashboard without the admin nav group', async ({ page }) => {
  await loginSeeker(page);
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.locator('.snav')).not.toContainText('Администрирование');
});

test('seeker is bounced from a direct /admin URL', async ({ page }) => {
  await loginSeeker(page);
  await expect(page).toHaveURL(/\/dashboard$/);
  await page.goto('/admin/moderation');
  await expect(page).toHaveURL(/\/dashboard$/);
});
