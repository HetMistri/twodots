# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: negative-security.spec.ts >> Negative authorization & privacy (must fail closed) >> wrong-role direct URL access to employer routes is blocked for employees
- Location: tests/e2e/negative-security.spec.ts:48:3

# Error details

```
Error: expect(page).toHaveURL(expected) failed

Expected pattern: /.*\/forbid/
Received string:  "http://localhost:5173/employer/search"
Timeout: 10000ms

Call log:
  - Expect "toHaveURL" with timeout 10000ms
    24 × locator resolved to <html>…</html>
       - unexpected value "http://localhost:5173/employer/search"

```

```yaml
- text: Not found
```

# Test source

```ts
  1   | import { test, expect } from '@playwright/test'
  2   | import { CandidatePreviewPage } from './page-objects/candidate-preview.po'
  3   | import { CandidateFullPage } from './page-objects/candidate-full.po'
  4   | 
  5   | // Synthetic candidate identifier — opaque, not real PII.
  6   | const CANDIDATE_ID = 'cand-e2e-001'
  7   | 
  8   | function employeeSession() {
  9   |   return {
  10  |     user: { id: 'emp-e2e-001', role: 'employee' as const, email: 'e2e-employee@example.test' },
  11  |     permissions: [],
  12  |   }
  13  | }
  14  | 
  15  | function employerSession() {
  16  |   return {
  17  |     user: { id: 'er-e2e-001', role: 'employer' as const, email: 'e2e-employer@example.test' },
  18  |     permissions: [],
  19  |   }
  20  | }
  21  | 
  22  | const WHITELIST_PREVIEW = {
  23  |   id: CANDIDATE_ID,
  24  |   anonymous_label: 'Candidate E2E',
  25  |   headline: 'Software engineer',
  26  |   city: 'Example City',
  27  |   experience_months: 36,
  28  |   category: 'Engineering',
  29  |   skills: ['TypeScript', 'React'],
  30  |   price_paise: 50000,
  31  | }
  32  | 
  33  | test.describe('Negative authorization & privacy (must fail closed)', () => {
  34  |   test('wrong-role direct URL access to admin routes is blocked', async ({ page }) => {
  35  |     // An employee session must not reach any /admin/* route.
  36  |     await page.route('**/v1/auth/me', (route) =>
  37  |       route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(employeeSession()) })
  38  |     )
  39  | 
  40  |     await page.goto('/admin/dashboard')
  41  |     await expect(page).toHaveURL(/.*\/forbid/)
  42  |     await expect(page.getByRole('heading', { name: '404', exact: true })).toBeVisible()
  43  | 
  44  |     // Admin-specific navigation/content must not be rendered.
  45  |     await expect(page.getByText(/Admin/i)).toHaveCount(0)
  46  |   })
  47  | 
  48  |   test('wrong-role direct URL access to employer routes is blocked for employees', async ({ page }) => {
  49  |     await page.route('**/v1/auth/me', (route) =>
  50  |       route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(employeeSession()) })
  51  |     )
  52  | 
  53  |     await page.goto('/employer/search')
> 54  |     await expect(page).toHaveURL(/.*\/forbid/)
      |                        ^ Error: expect(page).toHaveURL(expected) failed
  55  |     await expect(page.getByRole('heading', { name: '404', exact: true })).toBeVisible()
  56  |   })
  57  | 
  58  |   test('unentitled full-profile / CV access returns a uniform undiscoverable-404', async ({
  59  |     page,
  60  |   }) => {
  61  |     await page.route('**/v1/auth/me', (route) =>
  62  |       route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(employerSession()) })
  63  |     )
  64  |     await page.route('**/v1/employees/*/full', (route) =>
  65  |       route.fulfill({ status: 404, contentType: 'application/json', body: JSON.stringify({ error: 'not found' }) })
  66  |     )
  67  | 
  68  |     const full = new CandidateFullPage(page)
  69  |     await full.goto(CANDIDATE_ID)
  70  | 
  71  |     // Unknown / hidden / unentitled all collapse to the same not-found state —
  72  |     // no distinction that could enable enumeration.
  73  |     await expect(page.getByText(/Not found|Something went wrong/i)).toBeVisible()
  74  |     await expect(page.getByRole('heading', { level: 2 })).toHaveCount(0)
  75  |   })
  76  | 
  77  |   test('locked preview card renders no protected fields (no DOM leakage)', async ({ page }) => {
  78  |     await page.route('**/v1/auth/me', (route) =>
  79  |       route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(employerSession()) })
  80  |     )
  81  |     await page.route('**/v1/discovery/candidates/*/preview', (route) =>
  82  |       route.fulfill({
  83  |         status: 200,
  84  |         contentType: 'application/json',
  85  |         body: JSON.stringify(WHITELIST_PREVIEW),
  86  |       })
  87  |     )
  88  | 
  89  |     const preview = new CandidatePreviewPage(page)
  90  |     await preview.goto(CANDIDATE_ID)
  91  |     await preview.waitForPreview()
  92  | 
  93  |     const text = await preview.cardVisibleText()
  94  |     expect(text).toContain('Candidate E2E')
  95  |     expect(text).toContain('Engineering')
  96  | 
  97  |     // Protected fields are absent by type — they must not appear in the DOM at
  98  |     // all, not even CSS-hidden.
  99  |     expect(text).not.toMatch(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/)
  100 |     expect(text).not.toContain('@')
  101 |     expect(text).not.toContain('Full name')
  102 |     expect(text).not.toContain('Phone')
  103 |     expect(text).not.toContain('CV ref')
  104 |     expect(text).not.toContain('email')
  105 |     expect(text).not.toContain('phone')
  106 |   })
  107 | 
  108 |   test('CV download without entitlement fails closed (no file opened)', async ({ page }) => {
  109 |     await page.route('**/v1/auth/me', (route) =>
  110 |       route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(employerSession()) })
  111 |     )
  112 |     await page.route('**/v1/auth/csrf/', (route) =>
  113 |       route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ csrfToken: 'test-csrf' }) })
  114 |     )
  115 |     await page.route('**/v1/employees/*/full', (route) =>
  116 |       route.fulfill({
  117 |         status: 200,
  118 |         contentType: 'application/json',
  119 |         body: JSON.stringify({
  120 |           id: CANDIDATE_ID,
  121 |           full_name: 'E2E Employee',
  122 |           email: 'e2e-employee@example.test',
  123 |           phone: '+1 555 000 0000',
  124 |           headline: 'Engineer',
  125 |         }),
  126 |       })
  127 |     )
  128 |     await page.route('**/v1/employees/*/cv/download', (route) =>
  129 |       route.fulfill({ status: 404, contentType: 'application/json', body: JSON.stringify({ error: 'not found' }) })
  130 |     )
  131 | 
  132 |     const full = new CandidateFullPage(page)
  133 |     await full.goto(CANDIDATE_ID)
  134 |     await full.waitForProfile()
  135 | 
  136 |     const popups: string[] = []
  137 |     page.on('popup', (popup) => popups.push(popup.url()))
  138 | 
  139 |     await full.downloadCv()
  140 | 
  141 |     // Download must fail closed: no CV URL is opened in a new tab and we stay
  142 |     // on the profile page (nothing is granted without entitlement).
  143 |     expect(popups).toHaveLength(0)
  144 |     await expect(page).toHaveURL(new RegExp(`/employer/candidates/${CANDIDATE_ID}`))
  145 |   })
  146 | 
  147 |   test('session expiry mid-flow redirects to login with a sanitized same-origin next', async ({
  148 |     page,
  149 |   }) => {
  150 |     // Simulate an expired session: the session bootstrap returns 401.
  151 |     await page.route('**/v1/auth/me', (route) =>
  152 |       route.fulfill({ status: 401, contentType: 'application/json', body: JSON.stringify({ error: 'unauthenticated' }) })
  153 |     )
  154 | 
```