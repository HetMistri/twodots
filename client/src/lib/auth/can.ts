export type Role = 'employee' | 'employer' | 'subadmin' | 'superadmin'

export interface AuthState {
  user: { id: string; role: Role; email?: string } | null
  permissions: string[]
  status: 'loading' | 'authenticated' | 'unauthenticated'
}

export function hasRole(state: AuthState, role: Role): boolean {
  return state.user?.role === role
}

export function can(state: AuthState, perm: string): boolean {
  if (state.user?.role === 'superadmin') return true
  return state.permissions.includes(perm)
}