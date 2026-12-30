import { apiClient } from '../../lib/api/client'
import type { PlatformSettings } from './types'

export const adminApi = {
  settings: () => apiClient.get<PlatformSettings>('/v1/admin/settings'),
  updateSettings: (body: Partial<PlatformSettings>) => apiClient.put<PlatformSettings>('/v1/admin/settings', body),
  dashboard: () => apiClient.get<Record<string, unknown>>('/v1/admin/dashboard/summary'),
  users: () => apiClient.get<unknown>('/v1/admin/users'),
  employers: () => apiClient.get<unknown>('/v1/admin/employers'),
  employees: () => apiClient.get<unknown>('/v1/admin/employees'),
  orders: () => apiClient.get<unknown>('/v1/admin/orders'),
  payments: () => apiClient.get<unknown>('/v1/admin/payments'),
  purchases: () => apiClient.get<unknown>('/v1/admin/purchases'),
  downloads: () => apiClient.get<unknown>('/v1/admin/downloads'),
  auditLogs: () => apiClient.get<unknown>('/v1/admin/audit-logs'),
  refunds: (body: unknown) => apiClient.post<unknown>('/v1/admin/refunds', body),
  subadmins: () => apiClient.get<unknown>('/v1/admin/subadmins'),
  groups: () => apiClient.get<unknown>('/v1/admin/groups'),
  tickets: () => apiClient.get<unknown>('/v1/tickets/'),
  ticket: (id: string) => apiClient.get<unknown>(`/v1/tickets/${id}`),
  ticketMessages: (id: string, body: unknown) => apiClient.post<unknown>(`/v1/tickets/${id}/messages`, body),
  ticketAssign: (id: string, body: unknown) => apiClient.post<unknown>(`/v1/tickets/${id}/assign`, body),
  ticketAttachments: (id: string) => apiClient.get<unknown>(`/v1/tickets/${id}/attachments`),
  ticketEvents: (id: string) => apiClient.get<unknown>(`/v1/tickets/${id}/events`),
}
