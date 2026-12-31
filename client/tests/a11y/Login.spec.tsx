import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { configureAxe, renderA11y, runAxe } from './axe-config'

import Login from '../../src/pages/public/Login'

// Prevent real network calls from AuthProvider / apiClient during tests.
globalThis.fetch = vi.fn(() =>
  Promise.resolve(new Response('{}', { status: 401, headers: { 'content-type': 'application/json' } }))
)

vi.mock('../../src/features/auth/api', () => ({
  authApi: { login: vi.fn().mockResolvedValue(undefined) },
}))

beforeEach(() => {
  configureAxe()
  vi.clearAllMocks()
})

describe('Login — a11y (axe WCAG 2.1 AA)', () => {
  it('renders the login form with no axe violations', async () => {
    const { container } = renderA11y(<Login />)
    await waitFor(() => screen.getByRole('heading', { name: 'Welcome back' }))

    const results = await runAxe(container)

    // eslint-disable-next-line no-console
    console.table(
      results.violations.map((v) => ({ rule: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help }))
    )

    expect(results.violations).toEqual([])
  })

  it('associates each label with its input', async () => {
    renderA11y(<Login />)
    await waitFor(() => screen.getByRole('heading', { name: 'Welcome back' }))
    const emailInput = screen.getByLabelText(/Email address/)
    const passwordInput = screen.getByLabelText(/Password/)
    expect(emailInput).toBeTruthy()
    expect(passwordInput).toBeTruthy()
    expect(emailInput.getAttribute('type')).toBe('email')
    expect(passwordInput.getAttribute('type')).toBe('password')
  })

  it('renders a submit button and a forgot-password link', async () => {
    renderA11y(<Login />)
    await waitFor(() => screen.getByRole('heading', { name: 'Welcome back' }))
    expect(screen.getByRole('button', { name: 'Log in securely' })).toBeTruthy()
    expect(screen.getByRole('link', { name: 'Forgot password?' })).toBeTruthy()
  })
})
