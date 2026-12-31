import type { Page } from '../../lib/api/pagination'
import type { Education, EmployeeProfile, Experience } from '../employee/types'

export interface PreviewCandidate {
  id: number
  anonymous_label: string
  headline: string | null
  city: string | null
  experience_months: number | null
  /** Category NAME (not id) on preview payloads. */
  category: string | null
  skills: string[]
  price_paise: number | null
}

export interface CandidateListFilters {
  keyword?: string
  category?: string
  subcategory?: string
  city?: string
  experience_months?: number
}

export type CandidateListResponse = Page<PreviewCandidate>

export interface CartItem {
  id: number
  employee: PreviewCandidate
  profile_price_id: number
  price_version: number
  unit_price_paise: number
  currency: string
  added_at: string
}

export interface CartResponse {
  id: number | null
  items: CartItem[]
  total_paise: number
  currency: string
}

/** EmployeeProfile + experiences + educations (entitlement-gated, else 404). */
export interface FullProfile extends EmployeeProfile {
  experiences: Experience[]
  educations: Education[]
}
