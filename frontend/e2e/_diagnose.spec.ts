import { test, expect } from '@playwright/test';

// Throwaway diagnostic: instrument the isometric scene to find why the plates
// never become visible.
test('landing scene assembly', async ({ page }) => {
  await page.goto('/', { waitUntil: 'networkidle' });

  const env = await page.evaluate(() => ({
    reducedMotion: matchMedia('(prefers-reduced-motion:reduce)').matches,
    bigScreen: matchMedia('(min-width:861px)').matches,
    pointerFine: matchMedia('(pointer:fine)').matches,
    sceneHasSmode: document.querySelector('.scene')?.classList.contains('smode') ?? null,
    trackH: (document.querySelector('.scene-track') as HTMLElement)?.offsetHeight ?? null,
    innerH: window.innerHeight,
  }));
  console.log('ENV:', JSON.stringify(env));

  const track = await page.evaluate(() => (document.querySelector('.scene-track') as HTMLElement)?.offsetTop ?? 0);
  for (const frac of [0, 0.2, 0.4, 0.6, 0.8]) {
    await page.evaluate(({ track, frac }) => {
      const total = (document.querySelector('.scene-track') as HTMLElement).offsetHeight - window.innerHeight;
      window.scrollTo(0, track + total * frac);
    }, { track, frac });
    await page.waitForTimeout(400);
    const plates = await page.evaluate(() =>
      [...document.querySelectorAll('.plate')].map((p) => {
        const cs = getComputedStyle(p as HTMLElement);
        const r = (p as HTMLElement).getBoundingClientRect();
        return { op: cs.opacity, vis: cs.visibility, top: Math.round(r.top), h: Math.round(r.height) };
      }),
    );
    console.log(`frac=${frac}`, JSON.stringify(plates));
  }

  // Screenshot at full assembly.
  await page.evaluate(() => {
    const total = (document.querySelector('.scene-track') as HTMLElement).offsetHeight - window.innerHeight;
    const track = (document.querySelector('.scene-track') as HTMLElement).offsetTop;
    window.scrollTo(0, track + total * 0.95);
  });
  await page.waitForTimeout(500);
  await page.screenshot({ path: 'e2e/__screens/scene-assembled.png' });
  expect(true).toBe(true);
});
