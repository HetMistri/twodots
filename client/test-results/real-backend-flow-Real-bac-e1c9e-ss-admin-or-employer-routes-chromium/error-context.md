# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: real-backend-flow.spec.ts >> Real backend flow (frontend -> backend -> frontend, no API mocking) >> Negative security: cross-role access blocked >> employee cannot access admin or employer routes
- Location: tests/e2e/real-backend-flow.spec.ts:174:5

# Error details

```
Error: expect(page).toHaveURL(expected) failed

Expected pattern: /.*\/forbid/
Received string:  "http://localhost:5174/login?next=%2Fadmin%2Fdashboard"
Timeout: 10000ms

Call log:
  - Expect "toHaveURL" with timeout 10000ms
    4 × locator resolved to <html lang="en">…</html>
      - unexpected value "http://localhost:5174/admin/dashboard"
    20 × locator resolved to <html lang="en">…</html>
       - unexpected value "http://localhost:5174/login?next=%2Fadmin%2Fdashboard"

```

```yaml
- complementary:
  - link "Twodots home":
    - /url: /
    - text: Twodots
  - heading "Your talent, verified." [level=1]
  - paragraph: Privacy-safe previews
  - paragraph: Razorpay-secure payments
  - paragraph: You confirm every detail
- region "Welcome back":
  - link "← Back to home":
    - /url: /
  - heading "Welcome back" [level=1]
  - text: Email address *
  - textbox "Email address *"
  - text: Password *
  - textbox "Password *"
  - checkbox "Remember me on this device" [checked]
  - text: Remember me on this device
  - link "Forgot password?":
    - /url: /forgot-password
  - button "Log in securely"
  - paragraph:
    - text: New to Twodots?
    - link "Create an account":
      - /url: /register
```

# Test source

```ts
  83  |     ).toBeVisible()
  84  | 
  85  |     // --- 5. Review -> confirm ----------------------------------------------
  86  |     await reviewConfirm.goto()
  87  |     await expect(reviewConfirm.suggestedCategoryText).toBeVisible()
  88  |     await expect(reviewConfirm.confirmButton).toBeVisible()
  89  |     await reviewConfirm.confirm()
  90  | 
  91  |     // --- 6. Redirect to CV versions ----------------------------------------
  92  |     await expect(page).toHaveURL(/.*\/employee\/cv-versions/)
  93  |   })
  94  | 
  95  |   test('Employer purchase journey: register -> login -> search -> preview -> cart -> checkout -> no entitlement without payment', async ({
  96  |     page,
  97  |   }) => {
  98  |     const login = new LoginPage(page)
  99  |     const search = new SearchPage(page)
  100 |     const preview = new CandidatePreviewPage(page)
  101 |     const cart = new CartPage(page)
  102 |     const checkout = new CheckoutPage(page)
  103 |     const purchases = new PurchasesPage(page)
  104 |     const full = new CandidateFullPage(page)
  105 | 
  106 |     // --- 1. Login with active employer account -> /employer ----------------
  107 |     // Employer registration is skipped: registration creates an INACTIVE account
  108 |     // requiring OTP activation, and OTP entry cannot be automated (the code is
  109 |     // delivered by console-email only and is never exposed in any API response).
  110 |     // The pre-seeded active employer account is used instead, consistent with
  111 |     // the documented OTP limitation.
  112 |     await login.goto()
  113 |     await login.waitForLoginForm()
  114 |     await login.login(EMPLOYER_EMAIL, EMPLOYER_PASSWORD)
  115 |     await expect(page).toHaveURL(/.*\/employer$/)
  116 | 
  117 |     // --- 3. Search -> candidate results ------------------------------------
  118 |     await search.goto()
  119 |     await search.waitForResults()
  120 |     const count = await search.cardCount()
  121 |     expect(count).toBeGreaterThan(0)
  122 | 
  123 |     // --- 4. Add first candidate to cart, then view the locked preview ------
  124 |     await search.addToCartButtons.first().click()
  125 |     await search.clickCardHeading(0)
  126 |     await preview.waitForPreview()
  127 |     const previewText = await preview.cardVisibleText()
  128 |     expect(previewText).toBeTruthy()
  129 |     // Locked preview card must not leak protected fields.
  130 |     expect(previewText).not.toMatch(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/)
  131 |     expect(previewText).not.toContain('Full name')
  132 |     expect(previewText).not.toContain('Phone')
  133 |     expect(previewText).not.toContain('CV ref')
  134 | 
  135 |     // Capture the candidate id from the preview URL for the locked full-page check.
  136 |     const candidateId = page.url().match(/\/candidates\/([^\/]+)\/preview/)?.[1]
  137 |     expect(candidateId).toBeTruthy()
  138 | 
  139 |     // --- 5. Cart -> item present -------------------------------------------
  140 |     await cart.goto()
  141 |     await expect(cart.totalText).toBeVisible()
  142 |     expect(await cart.itemCount()).toBeGreaterThan(0)
  143 | 
  144 |     // --- 6. Checkout -> Pay now --------------------------------------------
  145 |     await checkout.goto()
  146 |     await checkout.waitForPayNow()
  147 |     await checkout.clickPayNow()
  148 |     await expect(checkout.verifyingPayment).toBeVisible()
  149 |     // Either the Razorpay SDK loads (public key delivered) or a graceful
  150 |     // config-error / failed state (key missing). Both are acceptable outcomes.
  151 |     await expect(
  152 |       page
  153 |         .locator('iframe[src*="razorpay"], script[src*="razorpay"]')
  154 |         .or(
  155 |           page.getByText(
  156 |             /config-error|Razorpay SDK not loaded|Payment failed|cart is unchanged/i
  157 |           )
  158 |         )
  159 |         .first()
  160 |     ).toBeVisible()
  161 | 
  162 |     // --- 7. Purchases -> empty state (no entitlement without payment) ------
  163 |     await purchases.goto()
  164 |     await expect(purchases.emptyState).toBeVisible()
  165 | 
  166 |     // --- 8. Full candidate page -> locked / not found without entitlement ---
  167 |     await full.goto(String(candidateId))
  168 |     const isForbid = page.url().includes('/forbid')
  169 |     const notFound = await page.getByText(/Not found|Something went wrong/i).count()
  170 |     expect(isForbid || notFound > 0).toBeTruthy()
  171 |   })
  172 | 
  173 |   test.describe('Negative security: cross-role access blocked', () => {
  174 |     test('employee cannot access admin or employer routes', async ({ page }) => {
  175 |       const login = new LoginPage(page)
  176 | 
  177 |       await login.goto()
  178 |       await login.waitForLoginForm()
  179 |       await login.login(EMPLOYEE_EMAIL, EMPLOYEE_PASSWORD)
  180 | 
  181 |       // /admin/dashboard must be forbidden for an employee.
  182 |       await page.goto('/admin/dashboard')
> 183 |       await expect(page).toHaveURL(/.*\/forbid/)
      |                          ^ Error: expect(page).toHaveURL(expected) failed
  184 |       await expect(page.getByRole('heading', { name: '404', exact: true })).toBeVisible()
  185 | 
  186 |       // /employer/search must be forbidden for an employee.
  187 |       await page.goto('/employer/search')
  188 |       await expect(page).toHaveURL(/.*\/forbid/)
  189 |       await expect(page.getByRole('heading', { name: '404', exact: true })).toBeVisible()
  190 |     })
  191 | 
  192 |     test('employer cannot access admin routes', async ({ page }) => {
  193 |       const login = new LoginPage(page)
  194 | 
  195 |       await login.goto()
  196 |       await login.waitForLoginForm()
  197 |       await login.login(EMPLOYER_EMAIL, EMPLOYER_PASSWORD)
  198 | 
  199 |       // /admin/dashboard must be forbidden for an employer.
  200 |       await page.goto('/admin/dashboard')
  201 |       await expect(page).toHaveURL(/.*\/forbid/)
  202 |       await expect(page.getByRole('heading', { name: '404', exact: true })).toBeVisible()
  203 |     })
  204 |   })
  205 | })
  206 | 
```