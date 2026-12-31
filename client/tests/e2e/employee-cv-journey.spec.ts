import { test, expect } from '@playwright/test'
import { LoginPage } from './page-objects/login.po'
import { EmployeeUploadCvPage } from './page-objects/employee-upload-cv.po'
import { EmployeeReviewConfirmPage } from './page-objects/employee-review-confirm.po'
import { DashboardPage } from './page-objects/dashboard.po'

const EMPLOYEE_EMAIL = 'e2e-employee@example.test'
const EMPLOYEE_PASSWORD = 'E2e.Secure1234!'

test.describe('Employee CV journey: upload → extraction → review → confirm', () => {
  test.use({ storageState: { cookies: [], origins: [] } })

  test('uploads a CV, reaches extraction, reviews and confirms (+ failed-manual branch)', async ({
    page,
  }) => {
    const login = new LoginPage(page)
    const uploadCv = new EmployeeUploadCvPage(page)
    const reviewConfirm = new EmployeeReviewConfirmPage(page)
    const dashboard = new DashboardPage(page)

    await login.login(EMPLOYEE_EMAIL, EMPLOYEE_PASSWORD)
    await dashboard.waitForDashboard()

    await uploadCv.goto()
    await expect(uploadCv.fileInput).toBeVisible()

    // Upload a CV fixture. The backend returns a presigned PUT URL + file ref;
    // the browser PUTs the file directly (no CV bytes touch the app server).
    await uploadCv.uploadFile('tests/e2e/fixtures/sample-cv.pdf')

    // Extraction polling ends in one of: ready → review; failed → manual-entry.
    await expect(
      page.getByText(/queued|processing|ready|manual-entry|failed/i)
    ).toBeVisible()

    await reviewConfirm.goto()
    await expect(reviewConfirm.suggestedCategoryText).toBeVisible()
    await expect(reviewConfirm.confirmButton).toBeVisible()

    // Confirm the (corrected) extracted fields.
    await reviewConfirm.confirm()

    // Confirmation posts to the server; on success the employee is returned to a
    // confirmable state on the dashboard.
    await dashboard.waitForDashboard()
  })

  test('failed extraction falls back to manual-entry state', async ({ page }) => {
    const login = new LoginPage(page)
    const uploadCv = new EmployeeUploadCvPage(page)

    await login.login(EMPLOYEE_EMAIL, EMPLOYEE_PASSWORD)

    await uploadCv.goto()
    await uploadCv.uploadFile('tests/e2e/fixtures/sample-cv.pdf')

    // When extraction fails the server reports failed; the UI offers a manual
    // entry path rather than inventing extracted data.
    await expect(page.getByText(/manual-entry|failed/i)).toBeVisible()
  })
})
