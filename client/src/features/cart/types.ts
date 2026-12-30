export interface CartItem {
  id: string
  employee_id: string
  anonymous_label?: string
  unit_price_paise: number
  version: number
}

export interface CartResponse {
  id: string
  items: CartItem[]
  total_paise: number
  currency: string
}