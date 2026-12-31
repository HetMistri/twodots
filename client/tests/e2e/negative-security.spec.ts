import { test, expect } from '@playwright/test'
import { CandidatePreviewPage } from './page-objects/candidate-preview.po'
import { CandidateFullPage } from './page-objects/candidate-full.po'

// Synthetic candidate identifier — opaque, not real PII.
const CANDIDATE_ID = 'cand-e2e-001'

function employeeSession() {
  return {
    user: { id: 'emp-e2e-001', role: 'employee' as const, email: 'e2e-employee@example.test' },
    permissions: [],
  }
}

function employerSession() {
  return {
    user: { id: 'er-e2e-001', role: 'employer' as const, email: 'e2e-employer@example.test' },
    permissions: [],
  }
}

const WHITELIST_PREVIEW = {
  id: CANDIDATE_ID,
  anonymous_label: 'Candidate E2E',
  headline: 'Software engineer',
  city: 'Example City',
  experience_months: 36,
  category: 'Engineering',
  skills: ['TypeScript', 'React'],
  price_paise: 50000,
}

test.describe('Negative authorization & privacy (must fail closed)', () => {
  test('wrong-role direct URL access to admin routes is blocked', async ({ page }) => {
    // An employee session must not reach any /admin/* route.
    await page.route('**/v1/auth/me', (route) =>
      route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(employeeSession()) })
    )

    await page.goto('/admin/dashboard')
    await expect(page).toHaveURL(/.*\/forbid/)
    await expect(page.getByRole('heading', { name: '404', exact: true })).toBeVisible()

    // Admin-specific navigation/content must not be rendered.
    await expect(page.getByText(/Admin/i)).toHaveCount(0)
  })

  test('wrong-role direct URL access to employer routes is blocked for employees', async ({ page }) => {
    await page.route('**/v1/auth/me', (route) =>
      route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(employeeSession()) })
    )

    await page.goto('/employer/search')
    await expect(page).toHaveURL(/.*\/forbid/)
    await expect(page.getByRole('heading', { name: '404', exact: true })).toBeVisible()
  })

  test('unentitled full-profile / CV access returns a uniform undiscoverable-404', async ({
    page,
  }) => {
    await page.route('**/v1/auth/me', (route) =>
      route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(employerSession()) })
    )
    await page.route('**/v1/employees/*/full', (route) =>
      route.fulfill({ status: 404, contentType: 'application/json', body: JSON.stringify({ error: 'not found' }) })
    )

    const full = new CandidateFullPage(page)
    await full.goto(CANDIDATE_ID)

    // Unknown / hidden / unentitled all collapse to the same not-found state —
    // no distinction that could enable enumeration.
    await expect(page.getByText(/Not found|Something went wrong/i)).toBeVisible()
    await expect(page.getByRole('heading', { level: 2 })).toHaveCount(0)
  })

  test('locked preview card renders no protected fields (no DOM leakage)', async ({ page }) => {
    await page.route('**/v1/auth/me', (route) =>
      route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(employerSession()) })
    )
    await page.route('**/v1/discovery/candidates/*/preview', (route) =>
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(WHITELIST_PREVIEW),
      })
    )

    const preview = new CandidatePreviewPage(page)
    await preview.goto(CANDIDATE_ID)
    await preview.waitForPreview()

    const text = await preview.cardVisibleText()
    expect(text).toContain('Candidate E2E')
    expect(text).toContain('Engineering')

    // Protected fields are absent by type — they must not appear in the DOM at
    // all, not even CSS-hidden.
    expect(text).not.toMatch(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/)
    expect(text).not.toContain('@')
    expect(text).not.toContain('Full name')
    expect(text).not.toContain('Phone')
    expect(text).not.toContain('CV ref')
    expect(text).not.toContain('email')
    expect(text).not.toContain('phone')
  })

  test('CV download without entitlement fails closed (no file opened)', async ({ page }) => {
    await page.route('**/v1/auth/me', (route) =>
      route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(employerSession()) })
    )
    await page.route('**/v1/auth/csrf/', (route) =>
      route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ csrfToken: 'test-csrf' }) })
    )
    await page.route('**/v1/employees/*/full', (route) =>
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: CANDIDATE_ID,
          full_name: 'E2E Employee',
          email: 'e2e-employee@example.test',
          phone: '+1 555 000 0000',
          headline: 'Engineer',
        }),
      })
    )
    await page.route('**/v1/employees/*/cv/download', (route) =>
      route.fulfill({ status: 404, contentType: 'application/json', body: JSON.stringify({ error: 'not found' }) })
    )

    const full = new CandidateFullPage(page)
    await full.goto(CANDIDATE_ID)
    await full.waitForProfile()

    const popups: string[] = []
    page.on('popup', (popup) => popups.push(popup.url()))

    await full.downloadCv()

    // Download must fail closed: no CV URL is opened in a new tab and we stay
    // on the profile page (nothing is granted without entitlement).
    expect(popups).toHaveLength(0)
    await expect(page).toHaveURL(new RegExp(`/employer/candidates/${CANDIDATE_ID}`))
  })

  test('session expiry mid-flow redirects to login with a sanitized same-origin next', async ({
    page,
  }) => {
    // Simulate an expired session: the session bootstrap returns 401.
    await page.route('**/v1/auth/me', (route) =>
      route.fulfill({ status: 401, contentType: 'application/json', body: JSON.stringify({ error: 'unauthenticated' }) })
    )

    await page.goto('/employee/upload-cv')

    // The 401 redirects to login carrying the intended path as `next`.
    await expect(page).toHaveURL(/.*\/login\?next=/)

    const url = page.url()
    const next = new URL(url).searchParams.get('next')
    expect(next).toBe('/employee/upload-cv')

    // `next` must be a sanitized same-origin path: starts with '/', no traversal.
    expect(next).toMatch(/^\/[\w/-]*$/)
    expect(next).not.toContain('..')
  })
})
