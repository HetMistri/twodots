import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { configureAxe, renderA11y, runAxe } from './axe-config'

import Checkout from '../../src/pages/employer/Checkout'
import { VerifyingPayment } from '../../src/components/ui/VerifyingPayment'

// Prevent real network calls from AuthProvider / apiClient during tests.
globalThis.fetch = vi.fn(() =>
  Promise.resolve(new Response('{}', { status: 401, headers: { 'content-type': 'application/json' } }))
)

vi.mock('../../src/features/discovery/api', () => ({
  discoveryApi: {
    candidates: vi.fn(),
    preview: vi.fn(),
    full: vi.fn(),
    cart: vi.fn().mockResolvedValue({ items: [], total_paise: 0, currency: 'INR' }),
    addToCart: vi.fn(),
    removeFromCart: vi.fn(),
  },
}))
vi.mock('../../src/features/checkout/api', () => ({
  checkoutApi: { createOrder: vi.fn().mockResolvedValue({ razorpay_order_id: 'ord_test', amount_paise: 0, currency: 'INR' }) },
}))

beforeEach(() => {
  configureAxe()
  vi.clearAllMocks()
})

describe('Checkout — a11y (axe WCAG 2.1 AA)', () => {
  it('renders checkout focus mode with no axe violations', async () => {
    const { container } = renderA11y(<Checkout />)
    await waitFor(() => screen.getByRole('heading', { name: 'Checkout' }))

    const results = await runAxe(container)

    // eslint-disable-next-line no-console
    console.table(
      results.violations.map((v) => ({ rule: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help }))
    )

    expect(results.violations).toEqual([])
  })

  it('renders a pay-now button and a total', () => {
    renderA11y(<Checkout />)
    expect(screen.getByRole('button', { name: 'Pay now' })).toBeTruthy()
    expect(screen.getByText(/Total:/)).toBeTruthy()
  })

  it('renders a live status region while payment is being verified', () => {
    renderA11y(<VerifyingPayment state="verifying" />)
    expect(screen.getByRole('status').getAttribute('aria-live')).toBe('polite')
  })
})
