import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class LoginPage extends BasePage {
  readonly urlPath = '/login'

  readonly emailInput: Locator = this.page.getByLabel('Email address')
  readonly passwordInput: Locator = this.page.getByLabel('Password')
  readonly submitButton: Locator = this.page.getByRole('button', { name: /^Log in securely|Logging in…$/ })
  readonly forgotPasswordLink: Locator = this.page.getByRole('link', { name: 'Forgot password?' })
  readonly errorAlert: Locator = this.page.getByRole('alert')
  readonly sessionExpiredNotice: Locator = this.page.getByRole('alert', {
    name: 'Your session expired. Please log in again.',
  })

  constructor(page: Page) {
    super(page)
  }

  async goto(): Promise<void> {
    await super.goto(this.urlPath)
  }

  async fillEmail(value: string): Promise<void> {
    await this.emailInput.fill(value)
  }

  async fillPassword(value: string): Promise<void> {
    await this.passwordInput.fill(value)
  }

  async submit(): Promise<void> {
    await this.submitButton.click()
  }

  async login(email: string, password: string): Promise<void> {
    await this.fillEmail(email)
    await this.fillPassword(password)
    await this.submit()
  }

  async waitForLoginForm(): Promise<void> {
    await this.page.getByRole('heading', { name: 'Welcome back' }).waitFor({ state: 'visible' })
  }
}
