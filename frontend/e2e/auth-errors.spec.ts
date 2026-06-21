import { test, expect } from '@playwright/test';

// Regression: a failed login/register must show the backend's real error, never
// the blanket "Сервер недоступен" (which masked wrong-password + bad consent).

test('wrong password shows the real error, not "server unavailable"', async ({ page }) => {
  await page.goto('/auth');
  await page.getByPlaceholder('you@example.com').fill('test.user@example.com');
  await page.getByPlaceholder('••••••••').first().fill('definitely-wrong');
  await page.getByRole('button', { name: 'Войти' }).click();
  const alert = page.locator('.alert-err');
  await expect(alert).toBeVisible();
  await expect(alert).not.toContainText('Сервер недоступен');
  await expect(alert).toContainText(/Invalid email or password|неверн/i);
});

test('registration with the current consent version reaches the pending screen', async ({ page }) => {
  const email = `e2e+${Date.now()}@example.com`;
  await page.goto('/auth');
  await page.getByRole('button', { name: 'Регистрация' }).click();
  await page.getByPlaceholder('you@example.com').fill(email);
  await page.getByPlaceholder('минимум 8 символов').fill('Sup3rSecret!');
  await page.getByPlaceholder('••••••••').fill('Sup3rSecret!');
  // Toggle the consent checkbox via its box (clicking the policy text would
  // follow the /policy link instead).
  await page.locator('.checkbox .cbox').click();
  await page.getByRole('button', { name: 'Создать аккаунт' }).click();
  // Success path lands on the "account pending moderation" view.
  await expect(page.getByText('Аккаунт на модерации')).toBeVisible();
});
