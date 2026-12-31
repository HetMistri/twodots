import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class PurchasesPage extends BasePage {
  readonly urlPath = '/employer/purchases'

  readonly tabPurchasedProfiles: Locator = this.page.getByRole('tab', { name: 'Purchased profiles' })
  readonly tabOrdersPayments: Locator = this.page.getByRole('tab', { name: 'Orders & payments' })
  readonly tabDownloads: Locator = this.page.getByRole('tab', { name: 'Downloads' })
  readonly purchasedProfilesList: Locator = this.page.locator('ul > li')
  readonly entitlementBadges: Locator = this.page.getByRole('status')
  readonly emptyState: Locator = this.page.getByText('Nothing here', { exact: true })
  readonly loadingState: Locator = this.page.getByText('Loading…', { exact: true })

  constructor(page: Page) {
    super(page)
  }

  async goto(): Promise<void> {
    await super.goto(this.urlPath)
  }

  async openTab(name: 'Purchased profiles' | 'Orders & payments' | 'Downloads'): Promise<void> {
    await this.page.getByRole('tab', { name }).click()
  }

  async purchasedProfileCount(): Promise<number> {
    return await this.purchasedProfilesList.count()
  }
}
