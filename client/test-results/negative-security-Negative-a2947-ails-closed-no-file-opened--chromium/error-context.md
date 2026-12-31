# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: negative-security.spec.ts >> Negative authorization & privacy (must fail closed) >> CV download without entitlement fails closed (no file opened)
- Location: tests/e2e/negative-security.spec.ts:108:3

# Error details

```
Test timeout of 30000ms exceeded.
```

```
Error: locator.waitFor: Test timeout of 30000ms exceeded.
Call log:
  - waiting for getByRole('heading', { level: 2 }) to be visible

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
  4  | export class CandidateFullPage extends BasePage {
  5  |   readonly urlPathPrefix = '/employer/candidates'
  6  | 
  7  |   readonly entitlementBadge: Locator = this.page.getByRole('status')
  8  |   readonly fullNameHeading: Locator = this.page.getByRole('heading', { level: 2 })
  9  |   readonly downloadCvButton: Locator = this.page.getByRole('button', { name: /Download CV|Preparing…/ })
  10 |   readonly errorState: Locator = this.page.getByRole('heading', { name: 'Something went wrong' }, { exact: true })
  11 | 
  12 |   constructor(page: Page) {
  13 |     super(page)
  14 |   }
  15 | 
  16 |   async goto(candidateId: string): Promise<void> {
  17 |     await super.goto(`${this.urlPathPrefix}/${candidateId}`)
  18 |   }
  19 | 
  20 |   async waitForProfile(): Promise<void> {
> 21 |     await this.fullNameHeading.waitFor({ state: 'visible' })
     |                                ^ Error: locator.waitFor: Test timeout of 30000ms exceeded.
  22 |   }
  23 | 
  24 |   async downloadCv(): Promise<void> {
  25 |     await this.downloadCvButton.click()
  26 |   }
  27 | }
  28 | 
```