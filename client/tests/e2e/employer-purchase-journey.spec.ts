import { test, expect } from '@playwright/test'
import { LoginPage } from './page-objects/login.po'
import { SearchPage } from './page-objects/search.po'
import { CandidatePreviewPage } from './page-objects/candidate-preview.po'
import { CartPage } from './page-objects/cart.po'
import { CheckoutPage } from './page-objects/checkout.po'
import { PurchasesPage } from './page-objects/purchases.po'
import { CandidateFullPage } from './page-objects/candidate-full.po'
import { EmployerDownloadsPage } from './page-objects/employer-downloads.po'

const EMPLOYER_EMAIL = 'e2e-employer@example.test'
const EMPLOYER_PASSWORD = 'E2e.Secure1234!'

test.describe('Employer purchase journey: search → preview → cart → checkout → purchases → download', () => {
  test.use({ storageState: { cookies: [], origins: [] } })

  test('search shows whitelist-only preview cards', async ({ page }) => {
    const login = new LoginPage(page)
    const search = new SearchPage(page)

    await login.login(EMPLOYER_EMAIL, EMPLOYER_PASSWORD)
    await search.goto()
    await search.waitForResults()

    // Candidate cards render the whitelist type only: anonymous label, skills,
    // experience, city, category, price — never email/phone/full name/CV ref.
    const count = await search.cardCount()
    expect(count).toBeGreaterThan(0)

    const firstHeading = await search.nthCardHeading(0)
    expect(firstHeading).toBeTruthy()

    const cardText = await page.locator('article').first().textContent()
    expect(cardText).toBeTruthy()
    // Protected fields must not appear in a locked preview card.
    expect(cardText ?? '').not.toMatch(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/)
    expect(cardText ?? '').not.toContain('Full name')
    expect(cardText ?? '').not.toContain('Phone')
    expect(cardText ?? '').not.toContain('CV ref')
  })

  test('preview card contains no protected fields (locked DOM)', async ({ page }) => {
    const login = new LoginPage(page)
    const search = new SearchPage(page)
    const preview = new CandidatePreviewPage(page)

    await login.login(EMPLOYER_EMAIL, EMPLOYER_PASSWORD)
    await search.goto()
    await search.waitForResults()

    await search.clickCardHeading(0)
    await preview.waitForPreview()

    const text = await preview.cardVisibleText()
    expect(text).toBeTruthy()
    expect(text).not.toMatch(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/)
    expect(text).not.toContain('Full name')
    expect(text).not.toContain('Phone')
    expect(text).not.toContain('CV ref')
  })

  test('cart, checkout and purchases enforce verified unlock only', async ({ page }) => {
    const login = new LoginPage(page)
    const cart = new CartPage(page)
    const checkout = new CheckoutPage(page)
    const purchases = new PurchasesPage(page)
    const full = new CandidateFullPage(page)
    const downloads = new EmployerDownloadsPage(page)

    await login.login(EMPLOYER_EMAIL, EMPLOYER_PASSWORD)

    // Cart page loads (add-to-cart from search is a no-op in the current build;
    // the cart page itself is still exercised directly).
    await cart.goto()
    await expect(cart.totalText).toBeVisible()

    // Checkout: clicking Pay now enters the verifying state. Because the Razorpay
    // public key delivery is unresolved, no SDK loads and the payment resolves to
    // a graceful failed state — nothing is unlocked.
    await checkout.goto()
    await checkout.clickPayNow()
    await expect(checkout.verifyingPayment).toBeVisible()
    await expect(page.getByText(/Payment failed|Razorpay SDK not loaded|cart is unchanged/i)).toBeVisible()

    // No entitlement is unlocked without a verified purchases refetch.
    await purchases.goto()
    await expect(purchases.emptyState).toBeVisible()

    // Full profile / CV download stays locked (undiscoverable-404 behavior) without
    // entitlement. The Download CV action must fail closed (no file opened).
    await full.goto('unknown-candidate-id')
    await expect(page.getByText(/Something went wrong|Not found/i)).toBeVisible()

    await downloads.goto()
    await expect(downloads.emptyState).toBeVisible()
  })
})
