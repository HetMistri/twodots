import { apiClient } from '../../lib/api/client'
import type { CheckoutOrder, PriceChangedResponse } from './types'

export const checkoutApi = {
  createOrder: (idempotencyKey: string) =>
    apiClient.post<CheckoutOrder>('/v1/employees/me/orders/checkout', {}, { idempotencyKey }),
}

export type { PriceChangedResponse }