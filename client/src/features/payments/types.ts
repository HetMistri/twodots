import type { Page } from '../../lib/api/pagination'
import type { OrderDetail } from '../checkout/types'

export type { OrderDetail }
export type OrderRecord = OrderDetail

export interface VerifyPaymentBody {
  razorpay_order_id: string
  razorpay_payment_id: string
  razorpay_signature: string
}

export interface Payment {
  id: number
  order_id: number
  razorpay_payment_id: string | null
  amount_paise: number
  currency: string
  status: string
  verified_at: string | null
  created_at: string
  updated_at: string
}

export interface Purchase {
  id: number
  employee_id: number
  employee_name: string
  order_id: number
  price_paise: number
  status: string
  created_at: string
}

export interface DownloadRecord {
  id: number
  employee_id: number
  cv_version: number
  downloaded_at: string
}

export interface DownloadResult {
  download_url: string
  cv_version: number
  expires_in: number
}

export interface CreateRefundBody {
  payment_id: number
  razorpay_refund_id: string
  amount_paise: number
  reason?: string
}

/** Refund creation records INTENT only; provider status arrives via webhook. */
export interface Refund {
  id: number
  payment_id: number
  razorpay_refund_id: string
  amount_paise: number
  currency?: string
  status?: string
  reason?: string | null
  created_at: string
}

export type OrderPage = Page<OrderDetail>
export type PaymentPage = Page<Payment>
export type PurchasePage = Page<Purchase>
export type DownloadPage = Page<DownloadRecord>
