import { apiClient } from '../../lib/api/client'
import type { PriceVersion, ListResponse } from './types'

export const pricingApi = {
  list: () => apiClient.get<ListResponse<PriceVersion> | PriceVersion[]>('/v1/pricing/profile-prices'),
  create: (body: Partial<PriceVersion>) => apiClient.post<PriceVersion>('/v1/pricing/profile-prices', body),
  retire: (id: string) => apiClient.post<PriceVersion>(`/v1/pricing/profile-prices/${id}/retire`, {}),
}