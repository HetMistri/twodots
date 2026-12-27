/**
 * VERIFY-001 / PW-001 — Phase 3 employee UI runtime tests.
 *
 * Mode: MOCKED API at the network layer (Playwright route interception).
 * No live Django/DB/ML stack was running (ports 3000/8000 both down at
 * discovery), and `npm run build` is broken by Phase 3 TS defects, so the
 * Vite dev server is used. Assertions are on visible text/roles.
 * Screenshots: only-on-failure (config).
 */
import { test, expect, type Page } from "@playwright/test";

const EMPLOYEE_USER = {
  id: 7,
  email: "emp@twodots.test",
  full_name: "Test Employee",
  role: "employee",
  permissions: [],
};

async function mockApi(page: Page, authed: boolean): Promise<void> {
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const json = (body: unknown, status = 200) =>
      route.fulfill({
        status,
        contentType: "application/json",
        body: JSON.stringify(body),
      });
    if (path === "/api/v1/auth/csrf/") return json({});
    if (path === "/api/v1/auth/me") {
      return authed
        ? json({ user: EMPLOYEE_USER, permissions: [] })
        : json({ code: "unauthorized", message: "Unauthorized" }, 401);
    }
    if (path === "/api/v1/me/dashboard") {
      return json({
        completion_percent: 40,
        profile_status: "in_progress",
        next_step: "Upload your CV",
        cv_status: "extracted",
      });
    }
    if (path === "/api/v1/me/profile") {
      return json({ id: 3, job_status: "looking", visibility: "public" });
    }
    if (path === "/api/v1/me/cv") return json([]);
    if (path === "/api/v1/me/cv/extraction") {
      return json({
        extracted_fields: { city: "Ahmedabad" },
        suggested_category: 1,
        confidence: 0.9,
        ml_model_version: "mock-1",
      });
    }
    if (path.startsWith("/api/v1/catalog/subcategories")) {
      return json({
        count: 1,
        next: null,
        previous: null,
        results: [
          { id: 1, name: "Software", slug: "software", category: 1, category_name: "Engineering", is_active: true },
        ],
      });
    }
    return json({ code: "not_found", message: `unmocked ${path}` }, 404);
  });
}

function collectPageErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(`console: ${m.text()}`);
  });
  return errors;
}

test("app loads: home renders hero without fatal page errors", async ({ page }) => {
  const errors = collectPageErrors(page);
  await mockApi(page, false);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Hire proven talent/ })).toBeVisible();
  expect(errors.filter((e) => e.startsWith("pageerror:"))).toEqual([]);
});

test.describe("unauthenticated employee routes redirect to login", () => {
  for (const route of [
    "/app/employee",
    "/app/employee/cv-upload",
    "/app/employee/extraction-review",
    "/app/employee/profile-confirm",
    "/app/employee/preferences",
  ]) {
    test(`anon ${route} -> /login`, async ({ page }) => {
      await mockApi(page, false);
      await page.goto(route);
      await expect(page).toHaveURL(/\/login/);
    });
  }
});

test("authenticated dashboard renders completion, status and next_step", async ({ page }) => {
  await mockApi(page, true);
  await page.goto("/app/employee");
  await expect(page.getByText("Profile completion")).toBeVisible();
  await expect(page.getByText("40%")).toBeVisible();
  await expect(page.getByText(/Status:/)).toBeVisible();
  await expect(page.getByText(/Next step:/)).toBeVisible();
  await expect(page.getByText(/CV status:/)).toBeVisible();
});

test("authenticated dashboard navigates to CV upload", async ({ page }) => {
  await mockApi(page, true);
  await page.goto("/app/employee");
  await expect(page.getByText("Profile completion")).toBeVisible();
  await page.getByRole("link", { name: /Upload CV/i }).click();
  await expect(page).toHaveURL(/\/app\/employee\/cv-upload/);
  await expect(page.getByRole("heading", { name: "Upload CV" })).toBeVisible();
});

test("authenticated extraction-review renders review heading", async ({ page }) => {
  await mockApi(page, true);
  await page.goto("/app/employee/extraction-review");
  await expect(page.getByRole("heading", { name: "Review extraction" })).toBeVisible();
});

test("authenticated profile-confirm renders heading", async ({ page }) => {
  await mockApi(page, true);
  await page.goto("/app/employee/profile-confirm");
  await expect(page.getByRole("heading", { name: "Confirm profile" })).toBeVisible();
});

test("authenticated preferences renders job-status and visibility controls", async ({ page }) => {
  await mockApi(page, true);
  await page.goto("/app/employee/preferences");
  await expect(page.getByRole("heading", { name: "Preferences" })).toBeVisible();
  await expect(page.getByLabel(/Visibility/i)).toBeVisible();
});
