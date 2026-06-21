import { test, expect } from '@playwright/test';

// Post-login smoke across every app route: each page must mount without a
// JavaScript exception (catches the ApiResponse `.data`-depth unwrap bugs that
// throw at render) and must not leak the literal "MOCK" placeholder into the UI.

const EMAIL = process.env.E2E_EMAIL ?? 'test.user@example.com';
const PASSWORD = process.env.E2E_PASSWORD ?? 'Sup3rSecret!';

const ROUTES = [
  '/dashboard',
  '/search',
  '/funnel',
  '/application',
  '/chat',
  '/interview',
  '/resumes',
  '/sources',
  '/analytics',
  '/notifications',
  '/settings',
  '/admin/moderation',
  '/admin/analytics',
  '/admin/users',
  '/admin/security',
];

test('every app route mounts cleanly with no leaked MOCK text', async ({ page }) => {
  const pageErrors: string[] = [];
  page.on('pageerror', (e) => pageErrors.push(`${page.url()} :: ${e.message}`));

  await page.goto('/auth');
  await page.getByPlaceholder('you@example.com').fill(EMAIL);
  await page.getByPlaceholder('••••••••').first().fill(PASSWORD);
  await page.getByRole('button', { name: 'Войти' }).click();
  await expect(page).toHaveURL(/\/dashboard$/);

  const leaks: string[] = [];
  for (const route of ROUTES) {
    await page.goto(route);
    await page.waitForTimeout(400);
    // The page shell must be present (no white screen / crashed boundary).
    await expect(page.locator('main.main, .mobile-main').first()).toBeVisible();
    const body = (await page.locator('body').innerText()).toUpperCase();
    if (body.includes('MOCK')) leaks.push(route);
  }

  expect(pageErrors, `JS exceptions:\n${pageErrors.join('\n')}`).toEqual([]);
  expect(leaks, `Routes leaking the literal "MOCK" into visible text: ${leaks.join(', ')}`).toEqual([]);
});
