import { apiClient } from '../../lib/api/client'
import type { Purchase, OrderRecord, DownloadRecord, DownloadResult } from './types'

function unwrap<T>(res: T[] | { items: T[] }): T[] {
  return Array.isArray(res) ? res : (res?.items ?? [])
}

export const purchasesApi = {
  purchases: async () => unwrap(await apiClient.get<Purchase[] | { items: Purchase[] }>('/v1/payments/purchases')),
  orders: async () => unwrap(await apiClient.get<OrderRecord[] | { items: OrderRecord[] }>('/v1/payments/orders')),
  downloads: async () => unwrap(await apiClient.get<DownloadRecord[] | { items: DownloadRecord[] }>('/v1/payments/downloads')),
  downloadCv: (employeeId: string) => apiClient.post<DownloadResult>(`/v1/employees/${employeeId}/cv/download`, {}),
}