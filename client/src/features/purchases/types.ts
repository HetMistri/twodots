export interface Purchase {
  id: string
  employee_id: string
  purchased_at: string
  full_name?: string
  headline?: string
}

export interface OrderRecord {
  id: string
  status: string
  total_paise: number
  currency: string
  created_at: string
  items?: Array<{ anonymous_label?: string; unit_price_paise: number; quantity: number }>
}

export interface DownloadRecord {
  id: string
  employee_id: string
  downloaded_at: string
  filename?: string
}

export type DownloadResult = { url: string }