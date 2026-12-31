import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class CheckoutPage extends BasePage {
  readonly urlPath = '/employer/checkout'

  readonly payNowButton: Locator = this.page.getByRole('button', { name: 'Pay now' })
  readonly verifyingPayment: Locator = this.page.getByRole('status', { name: /Verifying your payment|Waiting for confirmation|Payment failed|Payment confirmed/ })
  readonly errorAlert: Locator = this.page.getByRole('alert')
  readonly priceChangedDialog: Locator = this.page.getByRole('dialog', { name: /Price changed/ })
  readonly confirmNewPriceButton: Locator = this.page.getByRole('button', { name: 'Confirm new price' })
  readonly cancelPriceButton: Locator = this.page.getByRole('button', { name: 'Cancel' })
  readonly totalText: Locator = this.page.getByText(/Total:/)

  constructor(page: Page) {
    super(page)
  }

  async goto(): Promise<void> {
    await super.goto(this.urlPath)
  }

  async clickPayNow(): Promise<void> {
    await this.payNowButton.click()
  }

  async waitForPayNow(): Promise<void> {
    await this.payNowButton.waitFor({ state: 'visible' })
  }
}
