# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: auth-journey.spec.ts >> Auth journey: register → OTP → login >> login with valid credentials redirects to the employee dashboard
- Location: tests/e2e/auth-journey.spec.ts:55:3

# Error details

```
Test timeout of 30000ms exceeded.
```

```
Error: locator.waitFor: Test timeout of 30000ms exceeded.
Call log:
  - waiting for getByRole('heading', { name: 'Login' }) to be visible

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
  4  | export class LoginPage extends BasePage {
  5  |   readonly urlPath = '/login'
  6  | 
  7  |   readonly emailInput: Locator = this.page.getByLabel('Email')
  8  |   readonly passwordInput: Locator = this.page.getByLabel('Password')
  9  |   readonly submitButton: Locator = this.page.getByRole('button', { name: /^Sign in|Signing in…$/ })
  10 |   readonly forgotPasswordLink: Locator = this.page.getByRole('link', { name: 'Forgot password?' })
  11 |   readonly errorAlert: Locator = this.page.getByRole('alert')
  12 |   readonly sessionExpiredNotice: Locator = this.page.getByRole('alert', {
  13 |     name: 'Your session expired. Please log in again.',
  14 |   })
  15 | 
  16 |   constructor(page: Page) {
  17 |     super(page)
  18 |   }
  19 | 
  20 |   async goto(): Promise<void> {
  21 |     await super.goto(this.urlPath)
  22 |   }
  23 | 
  24 |   async fillEmail(value: string): Promise<void> {
  25 |     await this.emailInput.fill(value)
  26 |   }
  27 | 
  28 |   async fillPassword(value: string): Promise<void> {
  29 |     await this.passwordInput.fill(value)
  30 |   }
  31 | 
  32 |   async submit(): Promise<void> {
  33 |     await this.submitButton.click()
  34 |   }
  35 | 
  36 |   async login(email: string, password: string): Promise<void> {
  37 |     await this.fillEmail(email)
  38 |     await this.fillPassword(password)
  39 |     await this.submit()
  40 |   }
  41 | 
  42 |   async waitForLoginForm(): Promise<void> {
> 43 |     await this.page.getByRole('heading', { name: 'Login' }).waitFor({ state: 'visible' })
     |                                                             ^ Error: locator.waitFor: Test timeout of 30000ms exceeded.
  44 |   }
  45 | }
  46 | 
```