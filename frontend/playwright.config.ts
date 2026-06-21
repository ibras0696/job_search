import { defineConfig, devices } from '@playwright/test';

// E2E against the running dev stack (docker compose). The frontend is served on
// :5173 and proxies /api to the api container, so these specs exercise the real
// backend end-to-end. Override the target with E2E_BASE_URL when needed.
const BASE_URL = process.env.E2E_BASE_URL ?? 'http://localhost:5173';

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  forbidOnly: !!process.env.CI,
  retries: 0,
  workers: 1,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: BASE_URL,
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'off',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
