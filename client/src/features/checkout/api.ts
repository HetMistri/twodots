import { apiClient } from '../../lib/api/client'
import type { OrderDetail, PriceChangedResponse } from './types'

export const checkoutApi = {
  createOrder: (idempotencyKey: string) =>
    apiClient.post<OrderDetail>(
      '/v1/employees/me/orders/checkout',
      { idempotency_key: idempotencyKey },
      { idempotencyKey },
    ),
  confirmCartPrice: (cartId: number, token: string) =>
    apiClient.post<PriceChangedResponse>(`/v1/employees/checkout/confirm/${cartId}`, { token }),
}

export type { PriceChangedResponse }
