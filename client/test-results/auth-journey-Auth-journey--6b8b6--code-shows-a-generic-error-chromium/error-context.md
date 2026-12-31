# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: auth-journey.spec.ts >> Auth journey: register → OTP → login >> OTP verification is enumeration-safe: wrong code shows a generic error
- Location: tests/e2e/auth-journey.spec.ts:29:3

# Error details

```
Test timeout of 30000ms exceeded.
```

```
Error: locator.waitFor: Test timeout of 30000ms exceeded.
Call log:
  - waiting for getByRole('heading', { name: 'Verify code' }) to be visible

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
  4  | export class OtpVerifyPage extends BasePage {
  5  |   readonly urlPath = '/otp-verify'
  6  | 
  7  |   readonly digitInputs: Locator[] = Array.from({ length: 6 }, (_, i) =>
  8  |     this.page.getByLabel(`Digit ${i + 1}`)
  9  |   )
  10 |   readonly verifyButton: Locator = this.page.getByRole('button', { name: /^Verify|Verifying…$/ })
  11 |   readonly resendButton: Locator = this.page.getByRole('button', { name: 'Resend code' })
  12 |   readonly errorAlert: Locator = this.page.getByRole('alert')
  13 | 
  14 |   constructor(page: Page) {
  15 |     super(page)
  16 |   }
  17 | 
  18 |   async goto(purpose: string = 'register'): Promise<void> {
  19 |     await super.goto(`${this.urlPath}?purpose=${encodeURIComponent(purpose)}`)
  20 |   }
  21 | 
  22 |   async fillCode(code: string): Promise<void> {
  23 |     if (code.length !== 6) {
  24 |       throw new Error(`OTP code must be 6 digits, got ${code.length}`)
  25 |     }
  26 |     for (let i = 0; i < 6; i++) {
  27 |       await this.digitInputs[i].fill(code[i])
  28 |     }
  29 |   }
  30 | 
  31 |   async submit(): Promise<void> {
  32 |     await this.verifyButton.click()
  33 |   }
  34 | 
  35 |   async waitForForm(): Promise<void> {
> 36 |     await this.page.getByRole('heading', { name: 'Verify code' }).waitFor({ state: 'visible' })
     |                                                                   ^ Error: locator.waitFor: Test timeout of 30000ms exceeded.
  37 |   }
  38 | }
  39 | 
```