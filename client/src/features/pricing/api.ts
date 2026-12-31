import { apiClient } from '../../lib/api/client'
import type { Page } from '../../lib/api/pagination'
import type {
  CreatePriceBody,
  PriceVersion,
  PricingListParams,
  ResolvePriceResult,
} from './types'

function qs(params?: PricingListParams): string {
  if (!params) return ''
  const search = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') search.set(k, String(v))
  })
  const s = search.toString()
  return s ? `?${s}` : ''
}

/* Retire is PATCH {is_active:false} only (no /retire POST, no DELETE). */
export const pricingApi = {
  list: (params?: PricingListParams) =>
    apiClient.get<Page<PriceVersion>>(`/v1/pricing/profile-prices${qs(params)}`),
  create: (body: CreatePriceBody) =>
    apiClient.post<PriceVersion>('/v1/pricing/profile-prices', body),
  retire: (id: number) =>
    apiClient.patch<PriceVersion>(`/v1/pricing/profile-prices/${id}`, { is_active: false }),
  resolveForEmployee: (employeeId: number) =>
    apiClient.get<ResolvePriceResult>(`/v1/pricing/resolve/${employeeId}`),
}
