import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class SearchPage extends BasePage {
  readonly urlPath = '/employer/search'

  readonly searchInput: Locator = this.page.getByPlaceholder('Search candidates')
  readonly candidateCards: Locator = this.page.locator('article')
  readonly cardHeadings: Locator = this.page.locator('article h3')
  readonly addToCartButtons: Locator = this.page.getByRole('button', { name: 'Add to cart' })
  readonly filterCityInput: Locator = this.page.getByLabel('City')
  readonly filterCategoryInput: Locator = this.page.getByLabel('Category')
  readonly toggleViewButton: Locator = this.page.getByRole('button', { name: /Toggle view:/ })
  readonly emptyText: Locator = this.page.getByText('No candidates', { exact: true })

  constructor(page: Page) {
    super(page)
  }

  async goto(): Promise<void> {
    await super.goto(this.urlPath)
  }

  async waitForResults(): Promise<void> {
    await this.searchInput.waitFor({ state: 'visible' })
  }

  async cardCount(): Promise<number> {
    return await this.candidateCards.count()
  }

  async nthCardHeading(index: number): Promise<string | null> {
    return await this.cardHeadings.nth(index).textContent()
  }

  async clickCardHeading(index: number): Promise<void> {
    await this.cardHeadings.nth(index).click()
  }

  async fillSearch(value: string): Promise<void> {
    await this.searchInput.fill(value)
  }
}
