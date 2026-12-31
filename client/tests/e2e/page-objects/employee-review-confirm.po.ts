import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class EmployeeReviewConfirmPage extends BasePage {
  readonly urlPath = '/employee/review-confirm'

  readonly suggestedCategoryText: Locator = this.page.getByText(/Suggested category:/)
  readonly fieldInputs: Locator = this.page.locator('.ml-review-panel input')
  readonly confirmButton: Locator = this.page.getByRole('button', { name: /Confirm profile|Confirming…/ })
  readonly errorState: Locator = this.page.getByRole('heading', { name: 'Something went wrong' }, { exact: true })

  constructor(page: Page) {
    super(page)
  }

  async goto(): Promise<void> {
    await super.goto(this.urlPath)
  }

  async fieldCount(): Promise<number> {
    return await this.fieldInputs.count()
  }

  async fillField(index: number, value: string): Promise<void> {
    await this.fieldInputs.nth(index).fill(value)
  }

  async confirm(): Promise<void> {
    await this.confirmButton.click()
  }
}
