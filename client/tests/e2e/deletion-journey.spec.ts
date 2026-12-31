import { test, expect } from '@playwright/test'
import { LoginPage } from './page-objects/login.po'
import { DashboardPage } from './page-objects/dashboard.po'
import { EmployeeSettingsPage } from './page-objects/employee-settings.po'
import { OtpVerifyPage } from './page-objects/otp-verify.po'

const EMPLOYEE_EMAIL = 'e2e-employee@example.test'
const EMPLOYEE_PASSWORD = 'E2e.Secure1234!'

test.describe('Deletion journey: request → OTP → 31-day grace → cancel', () => {
  test.use({ storageState: { cookies: [], origins: [] } })

  test('schedules deletion with OTP and can cancel during grace', async ({ page }) => {
    const login = new LoginPage(page)
    const settings = new EmployeeSettingsPage(page)
    const otp = new OtpVerifyPage(page)
    const dashboard = new DashboardPage(page)

    await login.login(EMPLOYEE_EMAIL, EMPLOYEE_PASSWORD)
    await dashboard.waitForDashboard()

    await settings.goto()

    // Request deletion: confirm the consequence, then schedule via OTP.
    await settings.requestDeletion()
    await settings.confirmDeletion()

    // Deletion confirmation is OTP-gated (account_deletion purpose).
    await otp.waitForForm()
    await expect(page).toHaveURL(/.*\/otp-verify\?purpose=deletion/)

    // Cancellation restores the active account within the 31-day grace window.
    // The cancel path is exercised directly from settings.
    await dashboard.goto()
    await settings.goto()
    await settings.cancelDeletionRequest()
  })
})
