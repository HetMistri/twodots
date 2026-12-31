import { describe, it, expect } from 'vitest'
import { ApiError, ThrottleError, isApiError, isThrottleError, firstFieldError, errorMessage } from '../../src/lib/api/errors'

describe('errors', () => {
  it('ApiError holds status/code/fields', () => {
    const e = new ApiError(400, 'bad', 'E1', { email: ['required'] })
    expect(e.status).toBe(400)
    expect(e.code).toBe('E1')
    expect(e.fields?.email).toEqual(['required'])
    expect(e.message).toBe('bad')
    expect(isApiError(e)).toBe(true)
  })
  it('ThrottleError is ApiError 429', () => {
    const e = new ThrottleError(5, 'slow')
    expect(e.status).toBe(429)
    expect(e.retryAfter).toBe(5)
    expect(isThrottleError(e)).toBe(true)
    expect(isApiError(e)).toBe(true)
  })
  it('isThrottleError detects 429 ApiError', () => {
    const e = new ApiError(429, 'x')
    expect(isThrottleError(e)).toBe(true)
  })
  it('firstFieldError returns first message', () => {
    const e = new ApiError(400, 'x', undefined, { name: ['a', 'b'] })
    expect(firstFieldError(e, 'name')).toBe('a')
    expect(firstFieldError(e, 'missing')).toBeUndefined()
    expect(firstFieldError(new Error('x'), 'name')).toBeUndefined()
  })
  it('errorMessage strips leaked codes', () => {
    const e = new ApiError(400, 'E201: Something')
    expect(errorMessage(e)).toBe('Something')
  })
  it('errorMessage fallback', () => {
    expect(errorMessage(null)).toBe('Something went wrong. Please try again.')
  })
})
