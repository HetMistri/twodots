import { test, expect } from '@playwright/test'
import { RegisterPage } from './page-objects/register.po'
import { OtpVerifyPage } from './page-objects/otp-verify.po'
import { LoginPage } from './page-objects/login.po'
import { DashboardPage } from './page-objects/dashboard.po'

// Synthetic test accounts (`.test` is a reserved example domain — not real PII).
const EMPLOYEE_EMAIL = 'e2e-employee@example.test'
const EMPLOYEE_PASSWORD = 'E2e.Secure1234!'
const EMPLOYEE_FULL_NAME = 'E2E Employee'

test.describe('Auth journey: register → OTP → login', () => {
  test.use({ storageState: { cookies: [], origins: [] } })

  test('registers a new employee and lands on OTP verification', async ({ page }) => {
    const register = new RegisterPage(page)

    await register.goto()
    await register.waitForForm()

    await register.register(EMPLOYEE_FULL_NAME, EMPLOYEE_EMAIL, EMPLOYEE_PASSWORD)

    // Registration is enumeration-safe: the server never confirms whether the
    // email already exists; on success the browser is sent to OTP verification.
    await expect(page).toHaveURL(/.*\/otp-verify\?purpose=register/)
    await expect(register.errorAlert).toBeHidden()
  })

  test('OTP verification is enumeration-safe: wrong code shows a generic error', async ({ page }) => {
    const otp = new OtpVerifyPage(page)

    await otp.goto('register')
    await otp.waitForForm()

    await otp.fillCode('000000')
    await otp.submit()

    // Generic copy regardless of cause — never reveals which digit failed or
    // whether an account exists.
    await expect(otp.errorAlert).toContainText(/expired|incorrect|code/i)
  })

  test('login page loads and presents email/password fields', async ({ page }) => {
    const login = new LoginPage(page)

    await login.goto()
    await login.waitForLoginForm()

    await expect(login.emailInput).toBeVisible()
    await expect(login.passwordInput).toBeVisible()
    await expect(login.submitButton).toBeVisible()
    await expect(login.forgotPasswordLink).toBeVisible()
  })

  test('login with valid credentials redirects to the employee dashboard', async ({ page }) => {
    const login = new LoginPage(page)
    const dashboard = new DashboardPage(page)

    await login.goto()
    await login.waitForLoginForm()
    await login.login(EMPLOYEE_EMAIL, EMPLOYEE_PASSWORD)

    await dashboard.waitForDashboard()
    await expect(page).toHaveURL(/.*\/employee$/)
  })
})
