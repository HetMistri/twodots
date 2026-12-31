import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { configureAxe, renderA11y, runAxe } from './axe-config'

import Dashboard from '../../src/pages/employee/Dashboard'

// Prevent real network calls from AuthProvider / apiClient during tests.
globalThis.fetch = vi.fn(() =>
  Promise.resolve(new Response('{}', { status: 401, headers: { 'content-type': 'application/json' } }))
)

vi.mock('../../src/features/employee/api', () => ({
  employeeApi: {
    dashboard: vi.fn().mockResolvedValue({
      completion_percent: 25,
      profile_status: 'draft',
      next_step: 'confirm_profile',
      cv_status: 'ready',
      cv_version: 1,
      cv_extraction_status: 'ready',
      generated_cv_status: 'queued',
      generated_cv_version: null,
      profile_version: 1,
    }),
    profile: vi.fn().mockResolvedValue({
      id: 1,
      headline: '',
      summary: '',
      city: '',
      country: '',
      experience_months: null,
      expected_salary_paise: null,
      job_status: 'open_to_offers',
      category: null,
      subcategory: null,
      category_source: null,
      category_confidence: null,
      ml_model_version: null,
      skills: [],
      visibility: 'private',
      completion_percent: 25,
      confirmed_at: null,
      profile_picture_url: null,
      profile_picture_updated_at: null,
      profile_version: 1,
    }),
    updateProfile: vi.fn(),
    visibility: vi.fn(),
    experience: vi.fn(),
    addExperience: vi.fn(),
    education: vi.fn(),
    addEducation: vi.fn(),
    exportCsv: vi.fn(),
    deletionRequest: vi.fn(),
    cancelDeletion: vi.fn(),
  },
}))

beforeEach(() => {
  configureAxe()
  vi.clearAllMocks()
})

describe('Dashboard — a11y (axe WCAG 2.1 AA)', () => {
  it('renders the employee dashboard with no axe violations', async () => {
    const { container } = renderA11y(<Dashboard />)
    await waitFor(() => screen.getByRole('heading', { name: /Welcome back/ }))

    const results = await runAxe(container)

    // eslint-disable-next-line no-console
    console.table(
      results.violations.map((v) => ({ rule: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help }))
    )

    expect(results.violations).toEqual([])
  })

  it('renders the dashboard heading and next-step copy', async () => {
    renderA11y(<Dashboard />)
    await waitFor(() => screen.getByRole('heading', { name: /Welcome back/ }))
    expect(screen.getByText(/Your next step:/)).toBeTruthy()
  })
})
