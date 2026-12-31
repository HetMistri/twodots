import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class DashboardPage extends BasePage {
  readonly urlPath = '/employee'

  readonly heading: Locator = this.page.getByRole('heading', { name: /Welcome back,/ })
  readonly nextStepText: Locator = this.page.getByText(/Next step:/)
  readonly emptyState: Locator = this.page.getByText('Nothing here', { exact: true })
  readonly errorState: Locator = this.page.getByRole('heading', { name: 'Something went wrong' }, { exact: true })

  constructor(page: Page) {
    super(page)
  }

  async goto(): Promise<void> {
    await super.goto(this.urlPath)
  }

  async waitForDashboard(): Promise<void> {
    await this.heading.waitFor({ state: 'visible' })
  }
}
