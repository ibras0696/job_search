import { test, expect } from '@playwright/test';

// Regression for the "broken landing": the isometric scene used to never appear
// because overflow-x:hidden on .iso-landing killed position:sticky, so the plates
// scrolled off-screen before assembling. These assert the scene assembles in view.

test('landing hero renders', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('h1')).toContainText('Поток вакансий');
  await expect(page.getByRole('link', { name: 'Запустить автопилот' }).first()).toBeVisible();
});

test('isometric scene assembles in-viewport on scroll', async ({ page }) => {
  await page.goto('/');
  // Scroll near the end of the pinned scene-track so all three plates assemble.
  await page.evaluate(() => {
    const track = document.querySelector('.scene-track') as HTMLElement;
    const total = track.offsetHeight - window.innerHeight;
    window.scrollTo(0, track.offsetTop + total * 0.9);
  });
  await page.waitForTimeout(500);

  const { plates, viewportH } = await page.evaluate(() => ({
    viewportH: window.innerHeight,
    plates: [...document.querySelectorAll('.plate')].map((p) => {
      const cs = getComputedStyle(p as HTMLElement);
      const r = (p as HTMLElement).getBoundingClientRect();
      return { opacity: parseFloat(cs.opacity), top: r.top, bottom: r.bottom };
    }),
  }));
  expect(plates).toHaveLength(3);
  for (const pl of plates) {
    // Assembled = opaque AND still on screen (the bug left them opaque but at top<0).
    expect(pl.opacity).toBeGreaterThan(0.8);
    expect(pl.bottom).toBeGreaterThan(0);
    expect(pl.top).toBeLessThan(viewportH);
  }
});

test('CTA routes into the app at /auth', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('link', { name: 'Начать' }).first().click();
  await expect(page).toHaveURL(/\/auth$/);
  await expect(page.getByRole('button', { name: 'Войти' })).toBeVisible();
});
