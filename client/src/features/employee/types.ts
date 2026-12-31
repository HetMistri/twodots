export type Visibility = 'public' | 'private'

export interface EmployeeProfile {
  id: number
  headline: string
  summary: string
  city: string
  country: string
  experience_months: number | null
  expected_salary_paise: number | null
  job_status: string
  category: number | null
  subcategory: number | null
  category_source: string | null
  category_confidence: number | null
  ml_model_version: string | null
  skills: number[]
  visibility: Visibility
  completion_percent: number
  confirmed_at: string | null
  profile_picture_url: string | null
  profile_picture_updated_at: string | null
  profile_version: number
}

/** Writable subset of EmployeeProfile (category etc. are set via confirm). */
export type UpdateProfileBody = Partial<
  Pick<
    EmployeeProfile,
    | 'headline'
    | 'summary'
    | 'city'
    | 'country'
    | 'experience_months'
    | 'expected_salary_paise'
    | 'job_status'
    | 'skills'
    | 'visibility'
  >
>

export interface Experience {
  id: number
  title: string
  company: string
  start_date: string | null
  end_date: string | null
  is_current: boolean
  description: string
}

export type CreateExperienceBody = Omit<Experience, 'id'>
export type UpdateExperienceBody = Partial<CreateExperienceBody>

export interface Education {
  id: number
  institution: string
  degree: string
  field_of_study: string
  start_date: string | null
  end_date: string | null
  grade: string
}

export type CreateEducationBody = Omit<Education, 'id'>
export type UpdateEducationBody = Partial<CreateEducationBody>

export interface DashboardData {
  completion_percent: number
  profile_status: string
  next_step: string
  cv_status: string | null
  cv_version: number | null
  cv_extraction_status: string | null
  generated_cv_status: string | null
  generated_cv_version: number | null
  profile_version: number
}

export interface VisibilityResponse {
  visibility: Visibility
}

export interface ProfilePictureResponse {
  profile_picture_url: string | null
  profile_picture_updated_at: string | null
  profile_picture_mime_type: string
  profile_picture_size_bytes: number
}
