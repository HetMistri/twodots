export interface Purchase {
  id: string
  employee_id: string
  purchased_at: string
}

export interface OrderRecord {
  id: string
  status: string
  total_paise: number
  currency: string
  created_at: string
}

export interface DownloadRecord {
  id: string
  employee_id: string
  downloaded_at: string
}