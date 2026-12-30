export interface CheckoutOrder {
  order_id: string
  amount_paise: number
  currency: string
  razorpay_order_id?: string
  status?: string
  price_changed?: boolean
  old_total_paise?: number
  new_total_paise?: number
}

export interface PriceChangedResponse {
  price_changed: true
  old_total_paise: number
  new_total_paise: number
  currency: string
}

export type VerifyingState = 'verifying' | 'webhook-pending' | 'failed' | 'confirmed'