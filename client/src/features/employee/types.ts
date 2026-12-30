export interface EmployeeProfile {
  id: string
  full_name: string
  email: string
  phone?: string
  location?: string
  headline?: string
  summary?: string
  skills?: string[]
  visibility?: boolean
  available?: boolean
}

export interface DashboardData {
  profile_complete: boolean
  has_cv: boolean
  confirmed: boolean
  next_step?: string
}

export interface Experience {
  id: string
  title: string
  company: string
  start_date?: string
  end_date?: string
  description?: string
}

export interface Education {
  id: string
  degree: string
  institution: string
  year?: string
}