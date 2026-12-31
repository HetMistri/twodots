import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class EmployerDownloadsPage extends BasePage {
  readonly urlPath = '/employer/downloads'

  readonly heading: Locator = this.page.getByRole('heading', { name: 'Downloads' })
  readonly downloadRecords: Locator = this.page.locator('ul > li')
  readonly emptyState: Locator = this.page.getByText('Nothing here', { exact: true })

  constructor(page: Page) {
    super(page)
  }

  async goto(): Promise<void> {
    await super.goto(this.urlPath)
  }

  async recordCount(): Promise<number> {
    return await this.downloadRecords.count()
  }
}
