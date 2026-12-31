/* Flat backend error envelope: {code, message, fields?}.
 * Codes are for programmatic handling only; UI helpers surface message text. */

export interface ErrorEnvelope {
  code?: string
  message?: string
  detail?: string
  fields?: Record<string, string[]>
}

const FALLBACK_MESSAGE = 'Something went wrong. Please try again.'

export class ApiError extends Error {
  status: number
  code?: string
  fields?: Record<string, string[]>
  details?: unknown

  constructor(
    status: number,
    message: string,
    code?: string,
    fields?: Record<string, string[]>,
    details?: unknown,
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.fields = fields
    this.details = details
  }
}

export class ThrottleError extends ApiError {
  retryAfter?: number

  constructor(retryAfter?: number, message?: string, code?: string, fields?: Record<string, string[]>) {
    super(429, message ?? 'Too many requests. Please wait and try again.', code ?? 'throttled', fields)
    this.name = 'ThrottleError'
    this.retryAfter = retryAfter
  }
}

export function isApiError(err: unknown): err is ApiError {
  return err instanceof ApiError
}

export function isThrottleError(err: unknown): err is ThrottleError {
  return err instanceof ThrottleError || (isApiError(err) && err.status === 429)
}

/** First validation message for a field, if the error carries field errors. */
export function firstFieldError(err: unknown, field: string): string | undefined {
  if (!isApiError(err)) return undefined
  const messages = err.fields?.[field]
  return messages && messages.length > 0 ? messages[0] : undefined
}

function stripLeakedCode(message: string): string {
  // Never surface bare machine codes (e.g. "E201 ...") as UI copy.
  const stripped = message.replace(/^E\d{3}\b\s*[:-]?\s*/i, '').trim()
  return stripped.length > 0 ? stripped : FALLBACK_MESSAGE
}

/** User-safe message for any thrown value. Uses the backend message only. */
export function errorMessage(err: unknown): string {
  if (isApiError(err)) {
    return stripLeakedCode(err.message || FALLBACK_MESSAGE)
  }
  if (err instanceof Error && err.message) return stripLeakedCode(err.message)
  return FALLBACK_MESSAGE
}
