import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { configureAxe, renderA11y, runAxe } from './axe-config'

import Search from '../../src/pages/employer/Search'

// Prevent real network calls from AuthProvider / apiClient during tests.
globalThis.fetch = vi.fn(() =>
  Promise.resolve(new Response('{}', { status: 401, headers: { 'content-type': 'application/json' } }))
)

vi.mock('../../src/features/discovery/api', () => ({
  discoveryApi: {
    candidates: vi.fn().mockResolvedValue({ results: [], count: 0 }),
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

describe('Search — a11y (axe WCAG 2.1 AA)', () => {
  it('renders search results with no axe violations', async () => {
    const { container } = renderA11y(<Search />)
    // Wait for the react-query candidates request to resolve so the page
    // leaves its loading state before axe audits the DOM.
    await waitFor(() => screen.getByText(/Find your first candidate/))

    const results = await runAxe(container)

    // eslint-disable-next-line no-console
    console.table(
      results.violations.map((v) => ({ rule: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help }))
    )

    expect(results.violations).toEqual([])
  })

  it('renders the search bar, filter panel and view toggle', () => {
    renderA11y(<Search />)
    expect(screen.getByPlaceholderText('Search candidates')).toBeTruthy()
    expect(screen.getByLabelText('City')).toBeTruthy()
    expect(screen.getByRole('button', { name: /grid/i })).toBeTruthy()
    expect(screen.getByRole('button', { name: /list/i })).toBeTruthy()
  })
})
