import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen } from '@testing-library/react'
import { configureAxe, renderA11y, runAxe } from './axe-config'

import RegisterChooser from '../../src/pages/public/RegisterChooser'

// Prevent real network calls from AuthProvider / apiClient during tests.
globalThis.fetch = vi.fn(() =>
  Promise.resolve(new Response('{}', { status: 401, headers: { 'content-type': 'application/json' } }))
)

beforeEach(() => {
  configureAxe()
  vi.clearAllMocks()
})

describe('Register — a11y (axe WCAG 2.1 AA)', () => {
  it('renders the register chooser with no axe violations', async () => {
    const { container } = renderA11y(<RegisterChooser />)
    await new Promise((r) => setTimeout(r, 0))

    const results = await runAxe(container)

    // eslint-disable-next-line no-console
    console.table(
      results.violations.map((v) => ({ rule: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help }))
    )

    expect(results.violations).toEqual([])
  })

  it('renders a heading and two account-type links', () => {
    renderA11y(<RegisterChooser />)
    expect(screen.getByRole('heading', { name: 'Create your account' })).toBeTruthy()
    expect(screen.getByRole('link', { name: /employee/i })).toBeTruthy()
    expect(screen.getByRole('link', { name: /employer/i })).toBeTruthy()
  })
})
