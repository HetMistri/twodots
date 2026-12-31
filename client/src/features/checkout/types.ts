export interface OrderItem {
  id: number
  employee_id: number
  employee_name: string
  category_label: string
  subcategory_label: string
  price_version: number
  unit_price_paise: number
  currency: string
}

export interface OrderDetail {
  id: number
  idempotency_key: string
  cart_contents_hash: string
  total_paise: number
  currency: string
  status: string
  razorpay_order_id: string | null
  razorpay_payment_id: string | null
  items: OrderItem[]
  created_at: string
  updated_at: string
}

export type CheckoutOrder = OrderDetail

/** 409 price_changed carries fields.confirmation_token on the ApiError. */
export interface PriceChangedResponse {
  confirmed: boolean
  message: string
  confirmed_price_paise: number | null
}

export type CartPriceConfirmation = PriceChangedResponse

export type VerifyingState = 'verifying' | 'webhook-pending' | 'failed' | 'confirmed'
