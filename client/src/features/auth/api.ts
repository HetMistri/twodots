import { apiClient } from '../../lib/api/client'

export const authApi = {
  me: () => apiClient.get<{ user: { id: string; role: string; email?: string } | null; permissions: string[] }>('/v1/auth/me'),
  login: (body: { email: string; password: string }) => apiClient.post<{ user: { id: string; role: string; email?: string }; permissions: string[] }>('/v1/auth/login', body),
  logout: () => apiClient.post('/v1/auth/logout'),
  registerEmployee: (body: { email: string; password: string; full_name: string }) => apiClient.post('/v1/auth/register/employee', body),
  registerEmployer: (body: { email: string; password: string; company_name: string }) => apiClient.post('/v1/auth/register/employer', body),
  otpVerify: (body: { code: string; purpose: string }) => apiClient.post('/v1/auth/otp/verify', body),
  passwordResetRequest: (body: { email: string }) => apiClient.post('/v1/auth/password-reset/request', body),
  passwordResetConfirm: (body: { token: string; password: string }) => apiClient.post('/v1/auth/password-reset/confirm', body),
  csrf: () => apiClient.get<{ csrfToken: string }>('/v1/auth/csrf/'),
}