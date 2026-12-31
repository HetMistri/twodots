import { apiClient } from '../../lib/api/client'
import { pageParams } from '../../lib/api/pagination'
import type { Page } from '../../lib/api/pagination'
import type { OrderDetail } from '../checkout/types'
import type { DownloadPage, DownloadResult, PurchasePage } from '../payments/types'

function paged(page: number, pageSize: number): string {
  return new URLSearchParams(pageParams(page, pageSize) as unknown as Record<string, string>).toString()
}

export const purchasesApi = {
  purchases: (page = 1, pageSize = 20) =>
    apiClient.get<PurchasePage>(`/v1/payments/purchases?${paged(page, pageSize)}`),
  orders: (page = 1, pageSize = 20) =>
    apiClient.get<Page<OrderDetail>>(`/v1/payments/orders?${paged(page, pageSize)}`),
  downloads: (page = 1, pageSize = 20) =>
    apiClient.get<DownloadPage>(`/v1/payments/downloads?${paged(page, pageSize)}`),
  downloadCv: (employeeId: number) =>
    apiClient.post<DownloadResult>(`/v1/discovery/candidates/${employeeId}/cv/download`),
}
