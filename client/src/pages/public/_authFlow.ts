import { authApi } from '../../features/auth/api'
import type {
  InviteVerifyBody,
  LoginResponse,
  OtpPurpose,
  PasswordResetConfirmBody,
  RegisterEmployeeBody,
  RegisterEmployerBody,
} from '../../features/auth/types'
import { isThrottleError } from '../../lib/api/errors'
import type { ZodError } from 'zod'

/**
 * Shared helpers for the public auth pages (FE-PUBLIC-002).
 * All network calls delegate to the frozen authApi contract
 * (features/auth/api.ts); this module only adds navigation sanitisation,
 * role-home routing, and user-safe error classification.
 */

export type { OtpPurpose } from '../../features/auth/types'
export type { LoginResponse } from '../../features/auth/types'

export const authFlow = {
  login: (body: { email: string; password: string }): Promise<LoginResponse> =>
    authApi.login(body),
  registerEmployee: (body: RegisterEmployeeBody): Promise<unknown> =>
    authApi.registerEmployee(body),
  registerEmployer: (body: RegisterEmployerBody): Promise<unknown> =>
    authApi.registerEmployer(body),
  otpVerify: (body: { email: string; otp: string; purpose: OtpPurpose }): Promise<unknown> =>
    authApi.otpVerify(body),
  passwordResetRequest: (body: { email: string }): Promise<unknown> =>
    authApi.passwordResetRequest(body),
  passwordResetConfirm: (body: PasswordResetConfirmBody): Promise<unknown> =>
    authApi.passwordResetConfirm(body),
  inviteVerify: (body: InviteVerifyBody): Promise<unknown> => authApi.inviteVerify(body),
}

/** Accept only same-origin absolute paths: single leading slash, decoded, never protocol-relative. */
export function sanitizeNext(raw: string | null | undefined): string | null {
  if (!raw) return null
  let decoded: string
  try {
    decoded = decodeURIComponent(raw)
  } catch {
    return null
  }
  if (!decoded.startsWith('/')) return null
  if (decoded.startsWith('//') || decoded.startsWith('/\\')) return null
  if (decoded.includes('\\')) return null
  return decoded
}

export function roleHome(role: string | null | undefined): string {
  switch (role) {
    case 'employee':
      return '/employee'
    case 'employer':
      return '/employer'
    case 'subadmin':
    case 'superadmin':
      return '/admin'
    default:
      return '/'
  }
}

export function settingsPath(role: string | null | undefined): string {
  if (role === 'employee') return '/employee/settings'
  if (role === 'employer') return '/employer/settings'
  return '/'
}

export function parsePurpose(raw: string | null): OtpPurpose {
  if (raw === 'password_reset' || raw === 'account_deletion') return raw
  return 'registration'
}

/** First Zod issue per field path, as a field -> message map. */
export function zodFieldErrors(error: ZodError): Record<string, string> {
  const out: Record<string, string> = {}
  for (const issue of error.issues) {
    const key = String(issue.path[0] ?? '')
    if (key && !(key in out)) out[key] = issue.message
  }
  return out
}

/** User-safe throttle message with retry delay, or null when not throttled. Never renders raw codes. */
export function throttleMessage(err: unknown): string | null {
  if (!isThrottleError(err)) return null
  const retry = (err as { retryAfter?: number }).retryAfter
  if (typeof retry === 'number' && retry > 0) {
    return `Too many attempts. Please wait ${retry} seconds and try again.`
  }
  return 'Too many attempts. Please wait a moment and try again.'
}

/** Fetch/network failures surface as TypeError from fetch; no HTTP response was received. */
export function isNetworkError(err: unknown): boolean {
  return err instanceof TypeError
}
