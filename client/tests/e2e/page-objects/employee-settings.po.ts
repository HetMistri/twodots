import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class EmployeeSettingsPage extends BasePage {
  readonly urlPath = '/employee/settings'

  readonly exportMyDataButton: Locator = this.page.getByRole('button', { name: 'Export my data' })
  readonly requestDeletionButton: Locator = this.page.getByRole('button', { name: 'Request deletion' })
  readonly confirmDeletionButton: Locator = this.page.getByRole('button', { name: 'Confirm' })
  readonly cancelDeletionConfirmButton: Locator = this.page.getByRole('button', { name: 'Cancel' })
  readonly cancelDeletionButton: Locator = this.page.getByRole('button', { name: 'Cancel deletion' })

  constructor(page: Page) {
    super(page)
  }

  async goto(): Promise<void> {
    await super.goto(this.urlPath)
  }

  async requestDeletion(): Promise<void> {
    await this.requestDeletionButton.click()
  }

  async confirmDeletion(): Promise<void> {
    await this.confirmDeletionButton.click()
  }

  async cancelDeletionRequest(): Promise<void> {
    await this.cancelDeletionButton.click()
  }
}
