import { apiClient, downloadFile } from '../../lib/api/client'
import { pageParams } from '../../lib/api/pagination'
import type {
  AdminDashboardSummary,
  AdminUserDetail,
  AdminUserListItem,
  AuditLogPage,
  CreateGroupBody,
  CreateSubadminBody,
  Group,
  InviteSubadminBody,
  PlatformSettings,
  SettingRevision,
  SettingsUpdateResponse,
  SubadminUser,
  UpdateGroupBody,
  UpdateSettingsBody,
  UpdateSubadminBody,
} from './types'
import type { Page } from '../../lib/api/pagination'
import type { CreateRefundBody, Refund } from '../payments/types'

function qs(params: Record<string, unknown>): string {
  const search = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') search.set(k, String(v))
  })
  const s = search.toString()
  return s ? `?${s}` : ''
}

/* Raw-list endpoints (no envelope): users, groups, subadmins.
 * Audit logs return a manual page {count, results} (no next/previous). */
export const adminApi = {
  settings: () => apiClient.get<PlatformSettings>('/v1/platform/settings'),
  updateSettings: (body: UpdateSettingsBody) =>
    apiClient.patch<SettingsUpdateResponse>('/v1/platform/settings', body),
  revisions: () => apiClient.get<Page<SettingRevision>>('/v1/platform/settings/revisions'),
  revisionDetail: (n: number) =>
    apiClient.get<SettingRevision>(`/v1/platform/settings/revisions/${n}`),
  dashboardSummary: () =>
    apiClient.get<AdminDashboardSummary>('/v1/admin/dashboard/summary'),
  users: (params: { role?: string; search?: string } = {}) =>
    apiClient.get<AdminUserListItem[]>(`/v1/admin/users${qs(params)}`),
  userDetail: (id: number) => apiClient.get<AdminUserDetail>(`/v1/admin/users/${id}`),
  banUser: (id: number, body: { reason?: string } = {}) =>
    apiClient.patch<unknown>(`/v1/admin/users/${id}/ban`, body),
  reactivateUser: (id: number) =>
    apiClient.patch<unknown>(`/v1/admin/users/${id}/reactivate`),
  setUserGroups: (id: number, body: { group_ids: number[] }) =>
    apiClient.patch<unknown>(`/v1/admin/users/${id}/groups`, body),
  setUserPermissions: (id: number, body: { permission_ids: number[] }) =>
    apiClient.patch<unknown>(`/v1/admin/users/${id}/permissions`, body),
  userActivity: (id: number, page = 1, pageSize = 20) =>
    apiClient.get<{ count: number; results: unknown[] }>(
      `/v1/admin/users/${id}/activity?${new URLSearchParams(pageParams(page, pageSize) as unknown as Record<string, string>).toString()}`,
    ),
  exportUserCsv: (id: number): Promise<void> =>
    downloadFile(`/v1/admin/users/${id}/export-csv`, `user-${id}.csv`),
  requestUserDeletion: (id: number, body: { reason?: string } = {}) =>
    apiClient.post<unknown>(`/v1/admin/users/${id}/deletion-request`, body),
  groups: () => apiClient.get<Group[]>('/v1/admin/groups'),
  createGroup: (body: CreateGroupBody) => apiClient.post<Group>('/v1/admin/groups', body),
  updateGroup: (id: number, body: UpdateGroupBody) =>
    apiClient.patch<Group>(`/v1/admin/groups/${id}`, body),
  deleteGroup: (id: number) => apiClient.delete<void>(`/v1/admin/groups/${id}`),
  subadmins: () => apiClient.get<SubadminUser[]>('/v1/admin/subadmins'),
  createSubadmin: (body: CreateSubadminBody) =>
    apiClient.post<SubadminUser>('/v1/admin/subadmins', body),
  updateSubadmin: (id: number, body: UpdateSubadminBody) =>
    apiClient.patch<SubadminUser>(`/v1/admin/subadmins/${id}`, body),
  inviteSubadmin: (body: InviteSubadminBody) =>
    apiClient.post<unknown>('/v1/admin/subadmins/invite', body),
  auditLogs: (params: { action?: string; page?: number; page_size?: number } = {}) =>
    apiClient.get<AuditLogPage>(`/v1/admin/audit-logs${qs(params)}`),
  createRefund: (body: CreateRefundBody) =>
    apiClient.post<Refund>('/v1/payments/refunds', body),
}
