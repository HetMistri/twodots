import type { AuthState } from './can'
import { can as canFn } from './can'

export type NavVisibility = 'SHOW' | 'HIDE' | 'DISABLED-WITH-REASON'
export type NavBadge = 'SUPERADMIN-BADGED'

export interface NavItemInput {
  id: string
  label: string
  href: string
  permission?: string
  adminSurface?: boolean
  superadminOnly?: boolean
  icon?: string
}

export interface NavItemResolved {
  id: string
  label: string
  href: string
  permission?: string
  adminSurface?: boolean
  superadminOnly?: boolean
  icon?: string
  visibility: NavVisibility
  badge?: NavBadge
  reason?: string
}

// Permissions that are superadmin-only by metadata (UI_IMPLEMENTATION.md §3.5)
export const SUPERADMIN_ONLY_PERMISSIONS = new Set<string>([
  'manage_users',
  'export_user_data',
  'manage_subadmins',
  'manage_permission_groups',
])

export function isSuperadminOnly(item: NavItemInput): boolean {
  if (item.superadminOnly) return true
  if (item.permission && SUPERADMIN_ONLY_PERMISSIONS.has(item.permission)) return true
  return false
}

export function canPartially(item: NavItemInput, auth: AuthState): boolean {
  // An admin surface is partially visible to authenticated subadmins/admins
  // even when a specific permission is missing.
  if (!item.adminSurface) return false
  if (!auth.user) return false
  return auth.user.role === 'subadmin' || auth.user.role === 'superadmin'
}

export function whoCanGrant(item: NavItemInput): string {
  return `${item.label} requires ${item.permission ?? 'permission'} — request from superadmin`
}

export function buildNav(items: NavItemInput[], auth: AuthState): NavItemResolved[] {
  return items.map((item) => {
    if (!item.permission) {
      return { ...item, visibility: 'SHOW' }
    }
    if (auth.user?.role === 'superadmin') {
      const badge: NavBadge | undefined = isSuperadminOnly(item) ? 'SUPERADMIN-BADGED' : undefined
      return { ...item, visibility: 'SHOW', badge }
    }
    if (canFn(auth, item.permission)) {
      return { ...item, visibility: 'SHOW' }
    }
    if (item.adminSurface && canPartially(item, auth)) {
      return {
        ...item,
        visibility: 'DISABLED-WITH-REASON',
        reason: whoCanGrant(item),
      }
    }
    return { ...item, visibility: 'HIDE' }
  })
}

export function filterVisible(items: NavItemResolved[]): NavItemResolved[] {
  return items.filter((i) => i.visibility !== 'HIDE')
}
