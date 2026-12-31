import { apiClient, downloadFile } from '../../lib/api/client'
import type {
  ChangePasswordBody,
  ChangePasswordResponse,
  CsrfResponse,
  DeletionStatus,
  InviteVerifyBody,
  LoginResponse,
  MeProfile,
  MeResponse,
  OtpVerifyBody,
  PasswordResetConfirmBody,
  PasswordResetRequestBody,
  RegisterEmployeeBody,
  RegisterEmployerBody,
  RegisterResponse,
} from './types'

export const authApi = {
  me: () => apiClient.get<MeResponse>('/v1/auth/me'),
  login: (body: { email: string; password: string }) =>
    apiClient.post<LoginResponse>('/v1/auth/login', body),
  logout: () => apiClient.post<unknown>('/v1/auth/logout'),
  registerEmployee: (body: RegisterEmployeeBody) =>
    apiClient.post<RegisterResponse>('/v1/auth/register/employee', body),
  registerEmployer: (body: RegisterEmployerBody) =>
    apiClient.post<RegisterResponse>('/v1/auth/register/employer', body),
  otpVerify: (body: OtpVerifyBody) => apiClient.post<unknown>('/v1/auth/otp/verify', body),
  passwordResetRequest: (body: PasswordResetRequestBody) =>
    apiClient.post<unknown>('/v1/auth/password-reset/request', body),
  passwordResetConfirm: (body: PasswordResetConfirmBody) =>
    apiClient.post<unknown>('/v1/auth/password-reset/confirm', body),
  changePassword: (body: ChangePasswordBody) =>
    apiClient.patch<ChangePasswordResponse>('/v1/auth/me', body),
  meProfile: () => apiClient.get<MeProfile>('/v1/auth/me/profile'),
  updateMeProfile: (body: Record<string, unknown>) =>
    apiClient.patch<MeProfile>('/v1/auth/me/profile', body),
  deletionStatus: () => apiClient.get<DeletionStatus>('/v1/auth/me/deletion-status'),
  requestDeletion: (body: { reason?: string } = {}) =>
    apiClient.post<unknown>('/v1/auth/me/deletion-request', body),
  cancelDeletion: (body: { reason?: string } = {}) =>
    apiClient.post<unknown>('/v1/auth/me/deletion-request/cancel', body),
  exportCsv: (): Promise<void> => downloadFile('/v1/auth/me/export-csv', 'my-data.csv'),
  inviteVerify: (body: InviteVerifyBody) =>
    apiClient.post<unknown>('/v1/admin/subadmins/invite/verify', body),
  csrf: () => apiClient.get<CsrfResponse>('/v1/auth/csrf/'),
}
