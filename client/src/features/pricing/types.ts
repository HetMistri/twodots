import type { Page } from '../../lib/api/pagination'

export interface PriceVersion {
  id: number
  scope_type: string
  category: number | null
  subcategory: number | null
  category_name: string | null
  subcategory_name: string | null
  price_paise: number
  currency: string
  effective_from: string
  is_active: boolean
  version: number
  changed_by: number | null
  created_at: string
  updated_at: string
}

export type ProfilePrice = PriceVersion

export interface CreatePriceBody {
  scope_type: string
  category?: number | null
  subcategory?: number | null
  price_paise: number
  effective_from: string
}

export interface PricingListParams {
  scope_type?: string
  category?: number | string
  subcategory?: number | string
  is_active?: boolean | string
  page?: number
  page_size?: number
}

export interface ResolvePriceResult {
  scope_type: string
  price_paise: number
  currency: string
  version: number
  category: number | null
  subcategory: number | null
  category_name: string | null
  subcategory_name: string | null
  effective_from: string
}

export type ListResponse<T> = Page<T>
