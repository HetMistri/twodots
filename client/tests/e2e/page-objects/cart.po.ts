import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class CartPage extends BasePage {
  readonly urlPath = '/employer/cart'

  readonly cartItems: Locator = this.page.locator('ul > li')
  readonly removeButtons: Locator = this.page.getByRole('button', { name: 'Remove' })
  readonly totalText: Locator = this.page.getByText(/Total:/)
  readonly errorState: Locator = this.page.getByRole('heading', { name: 'Something went wrong' }, { exact: true })
  readonly loadingState: Locator = this.page.getByText('Loading…', { exact: true })

  constructor(page: Page) {
    super(page)
  }

  async goto(): Promise<void> {
    await super.goto(this.urlPath)
  }

  async itemCount(): Promise<number> {
    return await this.cartItems.count()
  }

  async nthItemLabel(index: number): Promise<string | null> {
    return await this.cartItems.nth(index).locator('span').first().textContent()
  }

  async removeItem(index: number): Promise<void> {
    await this.removeButtons.nth(index).click()
  }
}
