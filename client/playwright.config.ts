import { defineConfig, devices } from '@playwright/test'

/**
 * Playwright E2E configuration for Twodots.
 *
 * - Chromium only (additional browsers deferred to Phase 9.14).
 * - Retries only on CI; never locally.
 * - Screenshot + trace captured on failure.
 * - Tests assume a local dev backend is reachable (see .env.local / VITE_API_BASE_URL).
 *
 * NOTE: The backend is not started by this config; run the Django dev server
 * (http://localhost:8000) separately before executing the specs.
 */
export default defineConfig({
  testDir: './tests/e2e',
  timeout: 30 * 1000,
  expect: { timeout: 10 * 1000 },
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'list',
  use: {
    baseURL: 'http://localhost:5174',
    actionTimeout: 30 * 1000,
    navigationTimeout: 30 * 1000,
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
  webServer: {
    command: 'npm run dev',
    url: 'http://localhost:5174',
    reuseExistingServer: true,
    timeout: 120 * 1000,
  },
})