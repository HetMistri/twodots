import type { Page, Locator } from '@playwright/test'

export class BasePage {
  readonly page: Page

  constructor(page: Page) {
    this.page = page
  }

  /** Navigate to a path relative to the configured baseURL. */
  async goto(path: string): Promise<void> {
    await this.page.goto(path)
  }

  /** Wait for the URL to include the given substring. */
  async expectUrlToContain(substring: string): Promise<void> {
    await this.page.waitForURL((url) => url.pathname.includes(substring))
  }

  readonly alert = (): Locator => this.page.getByRole('alert')

  readonly heading = (name: string | RegExp): Locator => this.page.getByRole('heading', { name })

  readonly button = (name: string | RegExp): Locator => this.page.getByRole('button', { name })

  readonly link = (name: string | RegExp): Locator => this.page.getByRole('link', { name })

  readonly labelInput = (label: string): Locator => this.page.getByLabel(label)

  readonly text = (text: string | RegExp): Locator => this.page.getByText(text)

  /**
   * Capture the current URL pathname for assertions about redirects /
   * deep-link `next` handling. Avoids asserting on full URLs that include
   * environment-specific origins.
   */
  async currentPathname(): Promise<string> {
    return this.page.url().then((u) => new URL(u).pathname)
  }
}
