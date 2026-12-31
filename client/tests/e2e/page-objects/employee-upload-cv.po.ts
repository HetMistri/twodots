import type { Page, Locator } from '@playwright/test'
import { BasePage } from './base.po'

export class EmployeeUploadCvPage extends BasePage {
  readonly urlPath = '/employee/upload-cv'

  readonly fileInput: Locator = this.page.locator('input[type="file"]')
  readonly uploadStatus: Locator = this.page.locator('p.upload-status')
  readonly errorText: Locator = this.page.getByText(/Error|failed/i)

  constructor(page: Page) {
    super(page)
  }

  async goto(): Promise<void> {
    await super.goto(this.urlPath)
  }

  async uploadFile(filePath: string): Promise<void> {
    await this.fileInput.setInputFiles(filePath)
  }

  async statusText(): Promise<string | null> {
    return await this.uploadStatus.textContent()
  }
}
