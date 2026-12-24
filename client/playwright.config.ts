import { defineConfig, devices } from "@playwright/test";

/**
 * Twodots Phase 1.5 — Playwright E2E configuration.
 *
 * NOTE (QA): Playwright is NOT currently installed in client/ (absent from
 * package.json devDependencies, package-lock.json, and node_modules). This
 * config and the test files under client/tests/e2e/ are written so they can be
 * executed as soon as Playwright is added and `npx playwright install` is run.
 *
 * Base URL: Vite dev server on http://localhost:3000 (confirmed listening).
 * Backend API: http://localhost:8000/api/v1 (confirmed listening).
 */
export default defineConfig({
  testDir: "./tests/e2e",
  /* Run tests in files in parallel */
  fullyParallel: true,
  /* Fail the build on CI if you accidentally left test.only in the source. */
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 2 : undefined,
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL: "http://localhost:3000",
    headless: true,
    viewport: { width: 1280, height: 800 },
    ignoreHTTPSErrors: true,
    /* Capture trace only on failure to keep output small locally. */
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    /* Action timeout: navigation-heavy auth flows can be slow on first load. */
    actionTimeout: 15_000,
    navigationTimeout: 20_000,
  },
  /* Start dev servers before tests (commented out — dev servers run
     independently in this environment; uncomment when self-contained). */
  // webServer: {
  //   command: "npm run dev",
  //   url: "http://localhost:3000",
  //   reuseExistingServer: !process.env.CI,
  //   timeout: 120_000,
  // },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
});
