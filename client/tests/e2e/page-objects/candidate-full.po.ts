import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class CandidateFullPage extends BasePage {
  readonly urlPathPrefix = '/employer/candidates'

  readonly entitlementBadge: Locator = this.page.getByRole('status')
  readonly fullNameHeading: Locator = this.page.getByRole('heading', { level: 2 })
  readonly downloadCvButton: Locator = this.page.getByRole('button', { name: /Download CV|Preparing…/ })
  readonly errorState: Locator = this.page.getByRole('heading', { name: 'Something went wrong' }, { exact: true })

  constructor(page: Page) {
    super(page)
  }

  async goto(candidateId: string): Promise<void> {
    await super.goto(`${this.urlPathPrefix}/${candidateId}`)
  }

  async waitForProfile(): Promise<void> {
    await this.fullNameHeading.waitFor({ state: 'visible' })
  }

  async downloadCv(): Promise<void> {
    await this.downloadCvButton.click()
  }
}
