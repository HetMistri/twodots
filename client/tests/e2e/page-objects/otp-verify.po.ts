import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class OtpVerifyPage extends BasePage {
  readonly urlPath = '/otp-verify'

  readonly digitInputs: Locator[] = Array.from({ length: 6 }, (_, i) =>
    this.page.getByLabel(`Digit ${i + 1}`)
  )
  readonly verifyButton: Locator = this.page.getByRole('button', { name: /^Verify|Verifying…$/ })
  readonly resendButton: Locator = this.page.getByRole('button', { name: 'Resend code' })
  readonly errorAlert: Locator = this.page.getByRole('alert')

  constructor(page: Page) {
    super(page)
  }

  async goto(purpose: string = 'register'): Promise<void> {
    await super.goto(`${this.urlPath}?purpose=${encodeURIComponent(purpose)}`)
  }

  async fillCode(code: string): Promise<void> {
    if (code.length !== 6) {
      throw new Error(`OTP code must be 6 digits, got ${code.length}`)
    }
    for (let i = 0; i < 6; i++) {
      await this.digitInputs[i].fill(code[i])
    }
  }

  async submit(): Promise<void> {
    await this.verifyButton.click()
  }

  async waitForForm(): Promise<void> {
    await this.page.getByRole('heading', { name: 'Verify your code' }).waitFor({ state: 'visible' })
  }
}
