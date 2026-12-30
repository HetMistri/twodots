export class ApiError extends Error {
  status: number
  code?: string
  details?: unknown
  constructor(status: number, message: string, code?: string, details?: unknown) {
    super(message)
    this.status = status
    this.code = code
    this.details = details
  }
}

export class ThrottleError extends ApiError {
  retryAfter?: number
  constructor(retryAfter?: number) {
    super(429, 'Too many requests', 'THROTTLED')
    this.retryAfter = retryAfter
  }
}