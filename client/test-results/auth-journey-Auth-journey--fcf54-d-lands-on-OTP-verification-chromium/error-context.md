# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: auth-journey.spec.ts >> Auth journey: register → OTP → login >> registers a new employee and lands on OTP verification
- Location: tests/e2e/auth-journey.spec.ts:15:3

# Error details

```
Test timeout of 30000ms exceeded.
```

```
Error: locator.waitFor: Test timeout of 30000ms exceeded.
Call log:
  - waiting for getByRole('heading', { name: 'Employee Registration' }) to be visible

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
  4  | export class RegisterPage extends BasePage {
  5  |   readonly urlPath = '/register/employee'
  6  | 
  7  |   readonly fullNameInput: Locator = this.page.getByLabel('Full name')
  8  |   readonly emailInput: Locator = this.page.getByLabel('Email')
  9  |   readonly passwordInput: Locator = this.page.getByLabel('Password')
  10 |   readonly confirmPasswordInput: Locator = this.page.getByLabel('Confirm password')
  11 |   readonly termsCheckbox: Locator = this.page.getByLabel('I accept the terms')
  12 |   readonly submitButton: Locator = this.page.getByRole('button', { name: /^Create account|Creating…$/ })
  13 |   readonly errorAlert: Locator = this.page.getByRole('alert')
  14 | 
  15 |   constructor(page: Page) {
  16 |     super(page)
  17 |   }
  18 | 
  19 |   async goto(): Promise<void> {
  20 |     await super.goto(this.urlPath)
  21 |   }
  22 | 
  23 |   async fillFullName(value: string): Promise<void> {
  24 |     await this.fullNameInput.fill(value)
  25 |   }
  26 | 
  27 |   async fillEmail(value: string): Promise<void> {
  28 |     await this.emailInput.fill(value)
  29 |   }
  30 | 
  31 |   async fillPassword(value: string): Promise<void> {
  32 |     await this.passwordInput.fill(value)
  33 |   }
  34 | 
  35 |   async fillConfirmPassword(value: string): Promise<void> {
  36 |     await this.confirmPasswordInput.fill(value)
  37 |   }
  38 | 
  39 |   async acceptTerms(): Promise<void> {
  40 |     await this.termsCheckbox.check()
  41 |   }
  42 | 
  43 |   async submit(): Promise<void> {
  44 |     await this.submitButton.click()
  45 |   }
  46 | 
  47 |   async register(fullName: string, email: string, password: string): Promise<void> {
  48 |     await this.fillFullName(fullName)
  49 |     await this.fillEmail(email)
  50 |     await this.fillPassword(password)
  51 |     await this.fillConfirmPassword(password)
  52 |     await this.acceptTerms()
  53 |     await this.submit()
  54 |   }
  55 | 
  56 |   async waitForForm(): Promise<void> {
> 57 |     await this.page.getByRole('heading', { name: 'Employee Registration' }).waitFor({ state: 'visible' })
     |                                                                             ^ Error: locator.waitFor: Test timeout of 30000ms exceeded.
  58 |   }
  59 | }
  60 | 
```