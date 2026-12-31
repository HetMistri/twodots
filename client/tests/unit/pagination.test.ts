import { describe, it, expect } from 'vitest'
import { pageParams, isPage } from '../../src/lib/api/pagination'

describe('pagination', () => {
  it('pageParams defaults', () => {
    expect(pageParams()).toEqual({ page: 1, page_size: 20 })
  })
  it('clamps page size', () => {
    expect(pageParams(2, 100).page_size).toBe(50)
    expect(pageParams(2, 0).page_size).toBe(1)
  })
  it('normalizes page', () => {
    expect(pageParams(0, 10).page).toBe(1)
    expect(pageParams(2.5, 10).page).toBe(2)
    expect(pageParams(NaN, 10).page).toBe(1)
  })
  it('isPage detects', () => {
    expect(isPage({ count: 1, results: [] })).toBe(true)
    expect(isPage({ results: [] })).toBe(false)
    expect(isPage(null)).toBe(false)
    expect(isPage('x')).toBe(false)
  })
})
