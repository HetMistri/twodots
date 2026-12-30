export interface MeResponse {
  user: { id: string; role: string; email?: string } | null
  permissions: string[]
}

export interface LoginResponse {
  user: { id: string; role: string; email?: string }
  permissions: string[]
}

export interface RegisterEmployeeBody {
  email: string
  password: string
  full_name: string
}

export interface RegisterEmployerBody {
  email: string
  password: string
  company_name: string
}