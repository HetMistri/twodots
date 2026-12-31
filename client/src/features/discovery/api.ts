import { apiClient } from '../../lib/api/client'
import { pageParams } from '../../lib/api/pagination'
import type {
  CandidateListFilters,
  CandidateListResponse,
  CartItem,
  CartResponse,
  FullProfile,
  PreviewCandidate,
} from './types'

function qs(params: Record<string, unknown>): string {
  const search = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') search.set(k, String(v))
  })
  const s = search.toString()
  return s ? `?${s}` : ''
}

export const discoveryApi = {
  candidates: (filters: CandidateListFilters = {}, page = 1, pageSize = 20) =>
    apiClient.get<CandidateListResponse>(
      `/v1/discovery/candidates${qs({ ...filters, ...pageParams(page, pageSize) })}`,
    ),
  preview: (id: number) =>
    apiClient.get<PreviewCandidate>(`/v1/discovery/candidates/${id}/preview`),
  full: (id: number) => apiClient.get<FullProfile>(`/v1/employees/${id}/full`),
  cart: () => apiClient.get<CartResponse>('/v1/discovery/cart'),
  addToCart: (employee_id: number) =>
    apiClient.post<CartItem>('/v1/discovery/cart/items', { employee_id }),
  removeFromCart: (pk: number) =>
    apiClient.delete<void>(`/v1/discovery/cart/items/${pk}`),
}
