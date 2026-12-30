import { apiClient } from '../../lib/api/client'
import type { CandidateListFilters, CandidateListResponse, FullProfile, PreviewCandidate } from './types'
import type { CartResponse } from '../cart/types'

function qs(filters: CandidateListFilters & { page?: number }): string {
  const params = new URLSearchParams()
  Object.entries(filters).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') params.set(k, String(v))
  })
  const s = params.toString()
  return s ? `?${s}` : ''
}

export const discoveryApi = {
  candidates: (filters: CandidateListFilters = {}, page = 1) =>
    apiClient.get<CandidateListResponse>(`/v1/discovery/candidates${qs({ ...filters, page })}`),
  preview: (id: string) => apiClient.get<PreviewCandidate>(`/v1/discovery/candidates/${id}/preview`),
  full: (id: string) => apiClient.get<FullProfile>(`/v1/employees/${id}/full`),
  cart: () => apiClient.get<CartResponse>('/v1/discovery/cart'),
  addToCart: (employee_id: string) => apiClient.post<CartResponse>('/v1/discovery/cart/items', { employee_id }),
  removeFromCart: (pk: string) => apiClient.delete<void>(`/v1/discovery/cart/items/${pk}`),
}