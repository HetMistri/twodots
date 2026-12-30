import { apiClient } from '../../lib/api/client'
import type { Purchase, OrderRecord, DownloadRecord } from './types'

export const paymentsApi = {
  verify: (body: { razorpay_order_id: string; razorpay_payment_id: string; razorpay_signature: string }) =>
    apiClient.post<{ status: string }>('/v1/payments/razorpay/verify', body),
  orders: () => apiClient.get<OrderRecord[] | { items: OrderRecord[] }>('/v1/payments/orders'),
  purchases: () => apiClient.get<Purchase[] | { items: Purchase[] }>('/v1/payments/purchases'),
  downloads: () => apiClient.get<DownloadRecord[] | { items: DownloadRecord[] }>('/v1/payments/downloads'),
}