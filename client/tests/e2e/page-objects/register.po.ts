import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class RegisterPage extends BasePage {
  readonly urlPath = '/register/employee'

  readonly fullNameInput: Locator = this.page.getByLabel('Full name')
  readonly emailInput: Locator = this.page.getByLabel('Email')
  readonly passwordInput: Locator = this.page.getByLabel('Password')
  readonly confirmPasswordInput: Locator = this.page.getByLabel('Confirm password')
  readonly termsCheckbox: Locator = this.page.getByLabel('I accept the terms')
  readonly submitButton: Locator = this.page.getByRole('button', { name: /^Create account|Creating…$/ })
  readonly errorAlert: Locator = this.page.getByRole('alert')

  constructor(page: Page) {
    super(page)
  }

  async goto(): Promise<void> {
    await super.goto(this.urlPath)
  }

  async fillFullName(value: string): Promise<void> {
    await this.fullNameInput.fill(value)
  }

  async fillEmail(value: string): Promise<void> {
    await this.emailInput.fill(value)
  }

  async fillPassword(value: string): Promise<void> {
    await this.passwordInput.fill(value)
  }

  async fillConfirmPassword(value: string): Promise<void> {
    await this.confirmPasswordInput.fill(value)
  }

  async acceptTerms(): Promise<void> {
    await this.termsCheckbox.check()
  }

  async submit(): Promise<void> {
    await this.submitButton.click()
  }

  async register(fullName: string, email: string, password: string): Promise<void> {
    await this.fillFullName(fullName)
    await this.fillEmail(email)
    await this.fillPassword(password)
    await this.fillConfirmPassword(password)
    await this.acceptTerms()
    await this.submit()
  }

  async waitForForm(): Promise<void> {
    await this.page.getByRole('heading', { name: 'Employee Registration' }).waitFor({ state: 'visible' })
  }
}
