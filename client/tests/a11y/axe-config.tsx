import axe from 'axe-core'
import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import type { ReactElement } from 'react'

import { Providers } from '../../src/app/providers'

/**
 * Axe-core configuration for WCAG 2.1 AA automated accessibility testing.
 *
 * Twodots does NOT claim accessibility conformance (§8.5: "No accessibility
 * conformance is claimed for any shipped UI"). Every axe result below is
 * recorded as actual evidence, never aggregated into a conformance claim.
 */

/**
 * Axe run options limited to the WCAG 2.1 AA rule tags.
 */
export const AXE_WCAG_21_AA_OPTIONS = {
  runOnly: {
    type: 'tag',
    values: ['wcag2aa', 'wcag21aa'],
  },
  resultTypes: ['violations', 'passes', 'incomplete'],
} as const

/**
 * Configure axe once per test file. Disables rules that require a real
 * browser/assistive-technology context and cannot be validated in jsdom.
 */
export function configureAxe(): void {
  axe.configure({
    // axe-core applies rules by tag via runOnly; this keeps the reporter tidy.
    brand: {
      application: 'Twodots',
    },
    // No experimental rules; only stable WCAG 2.1 AA rules are evaluated.
  })
}

/**
 * Run axe against a rendered DOM container and return the results.
 * Results include violations, passes and incomplete checks so the caller
 * can record the exact state per screen.
 */
export async function runAxe(container: HTMLElement) {
  return await axe.run(container, AXE_WCAG_21_AA_OPTIONS)
}

/**
 * Render a component wrapped in the app providers and a memory router so
 * axe can inspect the full rendered output of a page (router links, form
 * labels, modals, etc.) without a real browser navigation.
 */
export function renderA11y(ui: ReactElement) {
  return render(
    <Providers>
      <MemoryRouter initialEntries={['/']}>{ui}</MemoryRouter>
    </Providers>
  )
}
