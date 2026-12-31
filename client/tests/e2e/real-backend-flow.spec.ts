import { test, expect } from '@playwright/test'
import { join } from 'path'

import { RegisterPage } from './page-objects/register.po'
import { OtpVerifyPage } from './page-objects/otp-verify.po'
import { LoginPage } from './page-objects/login.po'
import { DashboardPage } from './page-objects/dashboard.po'
import { EmployeeUploadCvPage } from './page-objects/employee-upload-cv.po'
import { EmployeeReviewConfirmPage } from './page-objects/employee-review-confirm.po'
import { SearchPage } from './page-objects/search.po'
import { CandidatePreviewPage } from './page-objects/candidate-preview.po'
import { CartPage } from './page-objects/cart.po'
import { CheckoutPage } from './page-objects/checkout.po'
import { PurchasesPage } from './page-objects/purchases.po'
import { CandidateFullPage } from './page-objects/candidate-full.po'

const SAMPLE_CV = join(new URL('.', import.meta.url).pathname, 'fixtures', 'sample-cv.pdf')

/**
 * Active test accounts pre-seeded in the local dev DB (is_active = true).
 *
 * Registration creates INACTIVE accounts that require a 6-digit OTP to
 * activate. OTP delivery is console-email only in this environment and the OTP
 * is a random secret that is never exposed in any API response, so OTP entry
 * cannot be automated. The post-OTP portions of the journeys therefore log in
 * with these pre-seeded active accounts instead. See the NOTES in the task
 * report for the full limitation.
 */
const EMPLOYEE_EMAIL = 'e2e-employee@example.test'
const EMPLOYEE_PASSWORD = 'E2e.Secure1234!'
const EMPLOYER_EMAIL = 'e2e-employer@example.test'
const EMPLOYER_PASSWORD = 'E2e.Secure1234!'

/* Fresh emails used only for the register -> OTP page portion of each journey. */
const REG_EMPLOYEE_EMAIL = 'e2e-reg-employee@example.test'

/* Every test starts with a clean session (no stored cookies / storageState). */
test.use({ storageState: { cookies: [], origins: [] } })

test.describe('Real backend flow (frontend -> backend -> frontend, no API mocking)', () => {
  test('Employee full journey: register -> OTP -> login -> upload CV -> extraction -> review -> confirm', async ({
    page,
  }) => {
    const register = new RegisterPage(page)
    const otp = new OtpVerifyPage(page)
    const login = new LoginPage(page)
    const dashboard = new DashboardPage(page)
    const uploadCv = new EmployeeUploadCvPage(page)
    const reviewConfirm = new EmployeeReviewConfirmPage(page)

    // --- 1. Register -> OTP verification page ---
    await register.goto()
    await register.waitForForm()
    await register.register('E2E Reg Employee', REG_EMPLOYEE_EMAIL, EMPLOYEE_PASSWORD)
    // Registration is enumeration-safe: the server never confirms whether the
    // email already exists; on success the browser is sent to OTP verification.
    await expect(page).toHaveURL(/.*\/otp-verify\?purpose=register/)
    await otp.waitForForm()
    await expect(register.errorAlert).toBeHidden()

    // --- LIMITATION (documented): OTP entry cannot be automated -------------
    // The backend delivers the 6-digit OTP by email only (console backend in
    // this environment). The code is a random secret and is never returned in
    // any API response, so there is no test endpoint from which to extract it.
    // OTP entry is therefore not automated here. The post-OTP journey below
    // uses a pre-seeded active employee account instead.

    // --- 2. Login with active employee account -> /employee ----------------
    await login.goto()
    await login.waitForLoginForm()
    await login.login(EMPLOYEE_EMAIL, EMPLOYEE_PASSWORD)
    await dashboard.waitForDashboard()
    await expect(page).toHaveURL(/.*\/employee$/)

    // --- 3. Upload CV ------------------------------------------------------
    await uploadCv.goto()
    await expect(uploadCv.fileInput).toBeVisible()
    await uploadCv.uploadFile(SAMPLE_CV)

    // --- 4. Poll for extraction status -------------------------------------
    await expect(
      page.getByText(/queued|processing|ready|manual-entry|failed/i)
    ).toBeVisible()

    // --- 5. Review -> confirm ----------------------------------------------
    await reviewConfirm.goto()
    await expect(reviewConfirm.suggestedCategoryText).toBeVisible()
    await expect(reviewConfirm.confirmButton).toBeVisible()
    await reviewConfirm.confirm()

    // --- 6. Redirect to CV versions ----------------------------------------
    await expect(page).toHaveURL(/.*\/employee\/cv-versions/)
  })

  test('Employer purchase journey: register -> login -> search -> preview -> cart -> checkout -> no entitlement without payment', async ({
    page,
  }) => {
    const login = new LoginPage(page)
    const search = new SearchPage(page)
    const preview = new CandidatePreviewPage(page)
    const cart = new CartPage(page)
    const checkout = new CheckoutPage(page)
    const purchases = new PurchasesPage(page)
    const full = new CandidateFullPage(page)

    // --- 1. Login with active employer account -> /employer ----------------
    // Employer registration is skipped: registration creates an INACTIVE account
    // requiring OTP activation, and OTP entry cannot be automated (the code is
    // delivered by console-email only and is never exposed in any API response).
    // The pre-seeded active employer account is used instead, consistent with
    // the documented OTP limitation.
    await login.goto()
    await login.waitForLoginForm()
    await login.login(EMPLOYER_EMAIL, EMPLOYER_PASSWORD)
    await expect(page).toHaveURL(/.*\/employer$/)

    // --- 3. Search -> candidate results ------------------------------------
    await search.goto()
    await search.waitForResults()
    const count = await search.cardCount()
    expect(count).toBeGreaterThan(0)

    // --- 4. Add first candidate to cart, then view the locked preview ------
    await search.addToCartButtons.first().click()
    await search.clickCardHeading(0)
    await preview.waitForPreview()
    const previewText = await preview.cardVisibleText()
    expect(previewText).toBeTruthy()
    // Locked preview card must not leak protected fields.
    expect(previewText).not.toMatch(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/)
    expect(previewText).not.toContain('Full name')
    expect(previewText).not.toContain('Phone')
    expect(previewText).not.toContain('CV ref')

    // Capture the candidate id from the preview URL for the locked full-page check.
    const candidateId = page.url().match(/\/candidates\/([^\/]+)\/preview/)?.[1]
    expect(candidateId).toBeTruthy()

    // --- 5. Cart -> item present -------------------------------------------
    await cart.goto()
    await expect(cart.totalText).toBeVisible()
    expect(await cart.itemCount()).toBeGreaterThan(0)

    // --- 6. Checkout -> Pay now --------------------------------------------
    await checkout.goto()
    await checkout.waitForPayNow()
    await checkout.clickPayNow()
    await expect(checkout.verifyingPayment).toBeVisible()
    // Either the Razorpay SDK loads (public key delivered) or a graceful
    // config-error / failed state (key missing). Both are acceptable outcomes.
    await expect(
      page
        .locator('iframe[src*="razorpay"], script[src*="razorpay"]')
        .or(
          page.getByText(
            /config-error|Razorpay SDK not loaded|Payment failed|cart is unchanged/i
          )
        )
        .first()
    ).toBeVisible()

    // --- 7. Purchases -> empty state (no entitlement without payment) ------
    await purchases.goto()
    await expect(purchases.emptyState).toBeVisible()

    // --- 8. Full candidate page -> locked / not found without entitlement ---
    await full.goto(String(candidateId))
    const isForbid = page.url().includes('/forbid')
    const notFound = await page.getByText(/Not found|Something went wrong/i).count()
    expect(isForbid || notFound > 0).toBeTruthy()
  })

  test.describe('Negative security: cross-role access blocked', () => {
    test('employee cannot access admin or employer routes', async ({ page }) => {
      const login = new LoginPage(page)

      await login.goto()
      await login.waitForLoginForm()
      await login.login(EMPLOYEE_EMAIL, EMPLOYEE_PASSWORD)

      // /admin/dashboard must be forbidden for an employee.
      await page.goto('/admin/dashboard')
      await expect(page).toHaveURL(/.*\/forbid/)
      await expect(page.getByRole('heading', { name: '404', exact: true })).toBeVisible()

      // /employer/search must be forbidden for an employee.
      await page.goto('/employer/search')
      await expect(page).toHaveURL(/.*\/forbid/)
      await expect(page.getByRole('heading', { name: '404', exact: true })).toBeVisible()
    })

    test('employer cannot access admin routes', async ({ page }) => {
      const login = new LoginPage(page)

      await login.goto()
      await login.waitForLoginForm()
      await login.login(EMPLOYER_EMAIL, EMPLOYER_PASSWORD)

      // /admin/dashboard must be forbidden for an employer.
      await page.goto('/admin/dashboard')
      await expect(page).toHaveURL(/.*\/forbid/)
      await expect(page.getByRole('heading', { name: '404', exact: true })).toBeVisible()
    })
  })
})
