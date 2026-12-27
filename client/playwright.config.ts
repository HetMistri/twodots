import { defineConfig, devices } from "@playwright/test";

/**
 * Twodots — Playwright E2E configuration (PW-001).
 *
 * Runs against the Vite dev server on http://localhost:3000, started by the
 * webServer block below. When PLAYWRIGHT_EXECUTABLE_PATH is set it is used
 * as the Chromium executable (e.g. the cached Chrome-for-Testing build at
 * ~/.cache/ms-playwright/chromium-1226/chrome-linux64/chrome on this
 * machine); otherwise Playwright's managed Chromium is used.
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
  outputDir: "/tmp/opencode/test-results",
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
    ...(process.env.PLAYWRIGHT_EXECUTABLE_PATH
      ? { launchOptions: { executablePath: process.env.PLAYWRIGHT_EXECUTABLE_PATH } }
      : {}),
  },
  webServer: {
    command: "npm run dev -- --port 3000 --strictPort",
    url: "http://localhost:3000",
    reuseExistingServer: false,
    timeout: 120_000,
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
});
