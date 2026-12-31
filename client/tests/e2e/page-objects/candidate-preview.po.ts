import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class CandidatePreviewPage extends BasePage {
  readonly urlPathPrefix = '/employer/candidates'

  readonly card: Locator = this.page.locator('article')
  readonly cardHeading: Locator = this.page.locator('article h3')
  readonly cardText: Locator = this.page.locator('article')

  constructor(page: Page) {
    super(page)
  }

  async goto(candidateId: string): Promise<void> {
    await super.goto(`${this.urlPathPrefix}/${candidateId}/preview`)
  }

  async waitForPreview(): Promise<void> {
    await this.cardHeading.waitFor({ state: 'visible' })
  }

  /**
   * Returns the visible text content of the preview card. Used to assert that
   * protected fields (email, phone, full name, CV ref) are absent from the DOM.
   */
  async cardVisibleText(): Promise<string> {
    return (await this.cardText.textContent()) ?? ''
  }

  async headingText(): Promise<string | null> {
    return await this.cardHeading.textContent()
  }
}
