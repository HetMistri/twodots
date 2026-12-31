# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: real-backend-flow.spec.ts >> Real backend flow (frontend -> backend -> frontend, no API mocking) >> Employee full journey: register -> OTP -> login -> upload CV -> extraction -> review -> confirm
- Location: tests/e2e/real-backend-flow.spec.ts:41:3

# Error details

```
Error: locator.fill: Error: strict mode violation: getByLabel('Password') resolved to 2 elements:
    1) <input value="" class="inp" type="password" id="emp-password" autocomplete="new-password"/> aka getByRole('textbox', { name: 'Password', exact: true })
    2) <input value="" class="inp" type="password" id="emp-password2" autocomplete="new-password"/> aka getByRole('textbox', { name: 'Confirm password' })

Call log:
  - waiting for getByLabel('Password')

```

# Page snapshot

```yaml
- generic [ref=e3]:
  - complementary [ref=e4]:
    - link "Twodots home" [ref=e5] [cursor=pointer]:
      - /url: /
      - generic [aria-hidden] [ref=e6]: "2"
      - text: Twodots
    - heading "Your talent, verified." [level=1] [ref=e7]
    - generic [ref=e8]:
      - paragraph [ref=e9]: Privacy-safe previews
      - paragraph [ref=e12]: Razorpay-secure payments
      - paragraph [ref=e15]: You confirm every detail
  - generic [ref=e19]:
    - heading "Create employee account" [level=1] [ref=e20]
    - paragraph [ref=e21]: You will review and confirm your profile before it can be discovered by employers.
    - generic [ref=e22]:
      - generic [ref=e23]:
        - generic [ref=e24]: Full name *
        - textbox "Full name" [ref=e25]: E2E Reg Employee
      - generic [ref=e26]:
        - generic [ref=e27]: Email *
        - textbox "Email" [active] [ref=e28]: e2e-reg-employee@example.test
      - generic [ref=e29]:
        - generic [ref=e30]:
          - generic [ref=e31]: Password *
          - textbox "Password" [ref=e32]
        - generic [ref=e33]:
          - generic [ref=e34]: Confirm password *
          - textbox "Confirm password" [ref=e35]
      - generic [ref=e36]:
        - generic [ref=e37]: Headline (optional)
        - textbox "Headline (optional)" [ref=e38]:
          - /placeholder: e.g. Frontend developer
      - generic [ref=e39]:
        - generic [ref=e40]:
          - generic [ref=e41]: City (optional)
          - textbox "City (optional)" [ref=e42]
        - generic [ref=e43]:
          - generic [ref=e44]: Phone (optional)
          - textbox "Phone (optional)" [ref=e45]
      - generic [ref=e47]:
        - checkbox "I accept the Terms of Service and Privacy Policy" [ref=e48] [cursor=pointer]
        - generic [ref=e49]:
          - text: I accept the
          - link "Terms of Service" [ref=e50] [cursor=pointer]:
            - /url: /terms
          - text: and
          - link "Privacy Policy" [ref=e51] [cursor=pointer]:
            - /url: /privacy
          - text: "*"
      - button "Create account" [ref=e52] [cursor=pointer]
    - paragraph [ref=e53]:
      - text: Already have an account?
      - link "Sign in" [ref=e54] [cursor=pointer]:
        - /url: /login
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
  9  |   readonly passwordInput: Locator = this.page.locator('#emp-password')
  10 |   readonly confirmPasswordInput: Locator = this.page.getByLabel('Confirm password')
  11 |   readonly termsCheckbox: Locator = this.page.locator('#emp-accept-terms')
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
> 32 |     await this.passwordInput.fill(value)
     |                              ^ Error: locator.fill: Error: strict mode violation: getByLabel('Password') resolved to 2 elements:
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
  57 |     await this.page.getByRole('heading', { name: 'Create employee account' }).waitFor({ state: 'visible' })
  58 |   }
  59 | }
  60 | 
```