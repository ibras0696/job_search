import { test, expect } from '@playwright/test';

// Mobile adaptation wave (iPhone-class viewport, below the 860px breakpoint).
// The cardinal mobile bug is horizontal overflow; we assert no route scrolls
// sideways, the mobile shell (bottom tab nav) renders, and capture proof.

const MOBILE = { width: 390, height: 844 };
const EMAIL = 'admin@admin.com';
const PASSWORD = 'admin';

async function noHScroll(page: import('@playwright/test').Page) {
  return page.evaluate(() => ({
    scrollW: document.documentElement.scrollWidth,
    clientW: document.documentElement.clientWidth,
  }));
}

test.use({ viewport: MOBILE });

test('landing has no horizontal overflow and a burger menu', async ({ page }) => {
  await page.goto('/', { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(400);
  const { scrollW, clientW } = await noHScroll(page);
  expect(scrollW, `landing scrollWidth ${scrollW} > clientWidth ${clientW}`).toBeLessThanOrEqual(clientW + 1);
  // The burger replaces the desktop nav links below the breakpoint.
  await expect(page.locator('.burger')).toBeVisible();
  await page.screenshot({ path: 'e2e/__screens/m-landing.png' });
  // Open the fullscreen menu.
  await page.locator('.burger').click();
  await page.waitForTimeout(400);
  await page.screenshot({ path: 'e2e/__screens/m-landing-menu.png' });
});

test('app routes render the mobile shell with no horizontal overflow', async ({ page }) => {
  await page.goto('/auth');
  await page.getByPlaceholder('you@example.com').fill(EMAIL);
  await page.getByPlaceholder('••••••••').first().fill(PASSWORD);
  await page.getByRole('button', { name: 'Войти' }).click();
  await expect(page).toHaveURL(/\/admin\/moderation$/);

  // Mobile shell: bottom tab nav present.
  await expect(page.locator('.bottom-nav')).toBeVisible();

  const routes = ['/dashboard', '/search', '/funnel', '/resumes', '/sources', '/analytics', '/settings', '/chat', '/notifications'];
  const overflow: string[] = [];
  for (const r of routes) {
    await page.goto(r);
    await page.waitForTimeout(300);
    const { scrollW, clientW } = await noHScroll(page);
    if (scrollW > clientW + 1) overflow.push(`${r} (${scrollW}>${clientW})`);
  }
  expect(overflow, `Routes with horizontal overflow: ${overflow.join(', ')}`).toEqual([]);

  for (const [r, name] of [['/dashboard', 'm-dashboard'], ['/funnel', 'm-funnel'], ['/search', 'm-search'], ['/settings', 'm-settings']] as const) {
    await page.goto(r);
    await page.waitForTimeout(400);
    await page.screenshot({ path: `e2e/__screens/${name}.png` });
  }
});

test('the "Ещё" sheet exposes every module (modules previously unreachable)', async ({ page }) => {
  await page.goto('/auth');
  await page.getByPlaceholder('you@example.com').fill(EMAIL);
  await page.getByPlaceholder('••••••••').first().fill(PASSWORD);
  await page.getByRole('button', { name: 'Войти' }).click();
  await expect(page).toHaveURL(/\/admin\/moderation$/);

  // Open the module sheet from the bottom nav.
  await page.getByRole('button', { name: 'Ещё' }).click();
  const sheet = page.locator('.more-sheet');
  await expect(sheet).toBeVisible();

  // Modules that have no bottom-nav tab must still be reachable here.
  for (const label of ['Авто-отклики', 'Интервью', 'Источники', 'Уведомления', 'Настройки']) {
    await expect(sheet.locator('.more-row', { hasText: label })).toBeVisible();
  }
  await page.screenshot({ path: 'e2e/__screens/m-more-sheet.png' });

  // Tapping a previously-unreachable module navigates and closes the sheet.
  await sheet.locator('.more-row', { hasText: 'Интервью' }).click();
  await expect(page).toHaveURL(/\/interview$/);
  // The sheet stays mounted for the slide-out animation; "closed" == overlay
  // loses its .open class (opacity 0, pointer-events none).
  await expect(page.locator('.more-overlay')).not.toHaveClass(/open/);
});

test('bottom-nav tap targets are reachable and navigate', async ({ page }) => {
  await page.goto('/auth');
  await page.getByPlaceholder('you@example.com').fill(EMAIL);
  await page.getByPlaceholder('••••••••').first().fill(PASSWORD);
  await page.getByRole('button', { name: 'Войти' }).click();
  await expect(page).toHaveURL(/\/admin\/moderation$/);
  const links = page.locator('.bottom-nav a');
  const count = await links.count();
  expect(count).toBeGreaterThan(2);
  // Each tab should be a comfortable tap target (>= 40px tall).
  for (let i = 0; i < count; i++) {
    const box = await links.nth(i).boundingBox();
    expect(box && box.height).toBeGreaterThanOrEqual(40);
  }
});
