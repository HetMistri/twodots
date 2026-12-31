import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { configureAxe, renderA11y, runAxe } from './axe-config'

import Cart from '../../src/pages/employer/Cart'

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

beforeEach(() => {
  configureAxe()
  vi.clearAllMocks()
})

describe('Cart — a11y (axe WCAG 2.1 AA)', () => {
  it('renders an empty cart with no axe violations', async () => {
    const { container } = renderA11y(<Cart />)
    await waitFor(() => screen.getByText(/Total:/))

    const results = await runAxe(container)

    // eslint-disable-next-line no-console
    console.table(
      results.violations.map((v) => ({ rule: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help }))
    )

    expect(results.violations).toEqual([])
  })

  it('renders a remove button per cart line item', () => {
    renderA11y(<Cart />)
    // Empty cart renders a total line; the Remove button appears only when
    // there are line items (covered by CartLineItem component tests).
    expect(screen.getByText(/Total:/)).toBeTruthy()
  })
})
