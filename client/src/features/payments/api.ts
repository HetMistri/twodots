import { apiClient } from '../../lib/api/client'
import { pageParams } from '../../lib/api/pagination'
import type { Page } from '../../lib/api/pagination'
import type { OrderDetail } from '../checkout/types'
import type {
  CreateRefundBody,
  DownloadPage,
  Payment,
  PaymentPage,
  PurchasePage,
  Refund,
  VerifyPaymentBody,
} from './types'

export const paymentsApi = {
  verify: (body: VerifyPaymentBody) =>
    apiClient.post<Payment>('/v1/payments/razorpay/verify', body),
  orders: (page = 1, pageSize = 20) =>
    apiClient.get<Page<OrderDetail>>(`/v1/payments/orders?${new URLSearchParams(pageParams(page, pageSize) as unknown as Record<string, string>).toString()}`),
  orderDetail: (id: number) => apiClient.get<OrderDetail>(`/v1/payments/orders/${id}`),
  payments: (page = 1, pageSize = 20) =>
    apiClient.get<PaymentPage>(`/v1/payments/payments?${new URLSearchParams(pageParams(page, pageSize) as unknown as Record<string, string>).toString()}`),
  purchases: (page = 1, pageSize = 20) =>
    apiClient.get<PurchasePage>(`/v1/payments/purchases?${new URLSearchParams(pageParams(page, pageSize) as unknown as Record<string, string>).toString()}`),
  downloads: (page = 1, pageSize = 20) =>
    apiClient.get<DownloadPage>(`/v1/payments/downloads?${new URLSearchParams(pageParams(page, pageSize) as unknown as Record<string, string>).toString()}`),
  createRefund: (body: CreateRefundBody) =>
    apiClient.post<Refund>('/v1/payments/refunds', body),
}
