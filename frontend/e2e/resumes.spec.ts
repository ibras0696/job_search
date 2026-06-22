import { test, expect } from '@playwright/test';

// Verifies the structured resume builder round-trips through the real backend:
// structured fields persist in resume.meta (PATCH /resumes/{id}) and survive a
// reload. Uses the API (shares the page's auth cookies) for setup/teardown so
// the UI assertions stay isolated from leftover state.
const EMAIL = process.env.E2E_EMAIL ?? 'admin@admin.com';
const PASSWORD = process.env.E2E_PASSWORD ?? 'admin';

async function login(page: import('@playwright/test').Page) {
  await page.goto('/auth');
  await page.getByPlaceholder('you@example.com').fill(EMAIL);
  await page.getByPlaceholder('••••••••').first().fill(PASSWORD);
  await page.getByRole('button', { name: 'Войти' }).click();
  await page.waitForURL((u) => !u.pathname.endsWith('/auth'), { timeout: 15000 });
}

const TEST_TITLE = 'E2E QA Resume';

test('resume builder persists structured fields and computes ATS', async ({ page }) => {
  test.setTimeout(60000);
  await login(page);

  // Setup: create a known, isolated resume via the API (shares auth cookies).
  const created = await page.request.post('/api/v1/resumes', {
    data: { title: TEST_TITLE, source_kind: 'text', raw_text: 'placeholder', is_default: false, meta: {} },
  });
  expect(created.ok()).toBeTruthy();
  const newId: string = (await created.json()).data.id;

  try {
    await page.goto('/resumes');
    // Select our resume in the switcher.
    await page.locator('select.input').selectOption({ label: TEST_TITLE });
    await expect(page.locator('input.input').first()).toHaveValue(TEST_TITLE);

    // Edit the role (scoped to the Контакты card to avoid the title field) + a skill.
    const contacts = page.locator('.ed-card', { hasText: 'Контакты' });
    await contacts.getByPlaceholder('Backend Engineer').fill('QA Automation Engineer');
    await page.locator('.skill-add').click();
    await page.getByPlaceholder('напр. Python').fill('Playwright');
    await page.keyboard.press('Enter');

    // The live preview reflects edits immediately.
    await expect(page.locator('#resume-paper .prole')).toHaveText('QA Automation Engineer');
    await expect(page.locator('#resume-paper .pskill', { hasText: 'Playwright' })).toBeVisible();

    // Wait for debounced autosave to flush, then hard-reload.
    await expect(page.locator('text=Сохранено')).toBeVisible({ timeout: 5000 });
    await page.reload();
    await page.locator('select.input').selectOption({ label: TEST_TITLE });

    // After reload the persisted meta is rendered back into editor + preview.
    await expect(page.locator('#resume-paper .prole')).toHaveText('QA Automation Engineer');
    await expect(page.locator('.skill-tag', { hasText: 'Playwright' })).toBeVisible();

    // ATS-safe toggle switches the paper rendering mode.
    await page.getByRole('button', { name: 'ATS-safe' }).click();
    await expect(page.locator('#resume-paper')).toHaveClass(/ats/);

    // Confirm persistence at the API layer too: meta carries the structured data.
    const fetched = await page.request.get(`/api/v1/resumes/${newId}`);
    const meta = (await fetched.json()).data.meta;
    expect(meta.contacts.role).toBe('QA Automation Engineer');
    expect(meta.skills).toContain('Playwright');
  } finally {
    // Teardown.
    await page.request.delete(`/api/v1/resumes/${newId}`);
  }
});
