# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: negative-security.spec.ts >> Negative authorization & privacy (must fail closed) >> locked preview card renders no protected fields (no DOM leakage)
- Location: tests/e2e/negative-security.spec.ts:77:3

# Error details

```
Test timeout of 30000ms exceeded.
```

```
Error: locator.waitFor: Test timeout of 30000ms exceeded.
Call log:
  - waiting for locator('article h3') to be visible

```

# Page snapshot

```yaml
- generic [active] [ref=e1]: Not found
```

# Test source

```ts
  1  | import type { Page, Locator } from '@playwright/test'
  2  | import { BasePage } from './base.po'
  3  | 
  4  | export class CandidatePreviewPage extends BasePage {
  5  |   readonly urlPathPrefix = '/employer/candidates'
  6  | 
  7  |   readonly card: Locator = this.page.locator('article')
  8  |   readonly cardHeading: Locator = this.page.locator('article h3')
  9  |   readonly cardText: Locator = this.page.locator('article')
  10 | 
  11 |   constructor(page: Page) {
  12 |     super(page)
  13 |   }
  14 | 
  15 |   async goto(candidateId: string): Promise<void> {
  16 |     await super.goto(`${this.urlPathPrefix}/${candidateId}/preview`)
  17 |   }
  18 | 
  19 |   async waitForPreview(): Promise<void> {
> 20 |     await this.cardHeading.waitFor({ state: 'visible' })
     |                            ^ Error: locator.waitFor: Test timeout of 30000ms exceeded.
  21 |   }
  22 | 
  23 |   /**
  24 |    * Returns the visible text content of the preview card. Used to assert that
  25 |    * protected fields (email, phone, full name, CV ref) are absent from the DOM.
  26 |    */
  27 |   async cardVisibleText(): Promise<string> {
  28 |     return (await this.cardText.textContent()) ?? ''
  29 |   }
  30 | 
  31 |   async headingText(): Promise<string | null> {
  32 |     return await this.cardHeading.textContent()
  33 |   }
  34 | }
  35 | 
```