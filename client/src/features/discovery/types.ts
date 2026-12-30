export interface PreviewCandidate {
  id: string
  anonymous_label: string
  headline?: string
  city?: string
  experience_months?: number
  category?: string
  skills?: string[]
  price_paise: number
}

export interface CandidateListFilters {
  keyword?: string
  category?: string
  subcategory?: string
  city?: string
  experience_months?: number
}

export interface CandidateListResponse {
  results: PreviewCandidate[]
  count: number
  next?: string | null
  previous?: string | null
}

export interface FullProfile {
  id: string
  full_name?: string
  email?: string
  phone?: string
  headline?: string
  city?: string
  experience_months?: number
  category?: string
  skills?: string[]
  cv_ref?: string
}