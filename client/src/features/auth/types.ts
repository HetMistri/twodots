import type { Role } from '../../lib/auth/can'

export type { Role }

export interface AuthUser {
  id: number
  email: string
  full_name: string | null
  phone: string | null
  role: Role
  is_active: boolean
  permissions: string[]
}

export interface MeResponse {
  user: AuthUser
  permissions: string[]
}

export type LoginResponse = MeResponse
export type ChangePasswordResponse = MeResponse

export interface RegisterEmployeeBody {
  full_name: string
  email: string
  password: string
  password2: string
  accept_terms: boolean
  headline?: string
  city?: string
  phone?: string
}

export interface RegisterEmployerBody {
  full_name: string
  email: string
  password: string
  password2: string
  accept_terms: boolean
  company_name: string
  website?: string
  address?: string
  phone?: string
  contact_email?: string
}

/** Registration returns {detail} only: no auto-login, no user payload. */
export interface RegisterResponse {
  detail: string
}

export type OtpPurpose = 'registration' | 'password_reset' | 'account_deletion'

export interface OtpVerifyBody {
  email: string
  otp: string
  purpose: OtpPurpose
}

export interface PasswordResetRequestBody {
  email: string
}

export interface PasswordResetConfirmBody {
  email: string
  otp: string
  password: string
  password2: string
}

export interface ChangePasswordBody {
  current_password: string
  password: string
  password2: string
}

/** Role-dependent (employee fields vs employer/company fields). */
export type MeProfile = Record<string, unknown>

export interface DeletionStatus {
  status: string
  scheduled: boolean
  deletion_scheduled_at: string | null
  deletion_reason: string | null
  days_remaining: number | null
  can_cancel: boolean
}

export interface InviteVerifyBody {
  email: string
  otp: string
  password: string
  password2: string
  full_name?: string
}

export interface CsrfResponse {
  csrfToken: string
}
