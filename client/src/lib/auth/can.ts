/* Roles and permission checks.
 * Backend permission strings: superadmins carry bare codenames ("manage_users"),
 * everyone else carries Django-style "app_label.codename" ("accounts.manage_users").
 * Normalisation (split on "." and take the last segment) unifies both forms
 * for stored lists AND for the requested permission. */
export type Role = 'employee' | 'employer' | 'subadmin' | 'superadmin'

export interface AuthUser {
  id: number
  email: string
  full_name?: string | null
  phone?: string | null
  role: Role
  is_active?: boolean
  permissions?: string[]
}

export interface AuthState {
  user: AuthUser | null
  /** Always stored normalised (bare codenames). */
  permissions: string[]
  status: 'loading' | 'authenticated' | 'unauthenticated'
}

export function normalizePermission(permission: string): string {
  const parts = permission.trim().split('.')
  return parts[parts.length - 1] ?? permission.trim()
}

export function normalizePermissions(permissions: readonly string[] | undefined | null): string[] {
  if (!permissions) return []
  return [...new Set(permissions.map(normalizePermission).filter((p) => p.length > 0))]
}

export function hasRole(
  state: Pick<AuthState, 'user'>,
  role: Role | readonly Role[],
): boolean {
  if (!state.user) return false
  return Array.isArray(role) ? role.includes(state.user.role) : state.user.role === role
}

/** Superadmins pass every check. Frontend checks are UX only, never security. */
export function can(state: Pick<AuthState, 'user' | 'permissions'>, perm: string): boolean {
  if (state.user?.role === 'superadmin') return true
  const wanted = normalizePermission(perm)
  const granted = normalizePermissions(state.permissions)
  return granted.includes(wanted)
}
