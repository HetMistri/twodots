/**
 * Navigation definition + resolution (FE-SHELL-002, frozen contract).
 *
 * Primary API:  buildNav(state) -> NavGroup[]
 *   state = { user: { id?, role, email?, full_name? } | null, permissions: string[] }
 *   permissions are BARE codenames (e.g. 'manage_categories'); superadmin can() is always true.
 *
 * Backward-compatible API (kept): buildNav(items, auth) -> NavItemResolved[]
 *   The old flat resolver over caller-supplied NavItemInput[] items. Only
 *   AppShell/SideNav consumed it; kept so any existing call site compiles.
 */

export type NavVisibility = 'SHOW' | 'HIDE' | 'DISABLED-WITH-REASON'
/** Free-form badge text rendered as the .cnt pill in SideNav (e.g. 'Superadmin'). */
export type NavBadge = string

/** Minimal structural auth shape — accepts both the legacy and frozen user shapes. */
export interface NavAuthState {
  user: {
    id?: string | number
    role: string
    email?: string
    full_name?: string | null
  } | null
  permissions: string[]
}

/** One sidebar entry. `icon` is a lucide-react string key mapped in SideNav. */
export interface NavItem {
  id: string
  label: string
  href: string
  icon?: string
  badge?: NavBadge
  /** When true (default), the item is aria-current for any descendant path. Dashboards set false. */
  matchPrefix?: boolean
  permission?: string
  disabled?: boolean
  reason?: string
}

export interface NavGroup {
  /** Group heading (.grp). Omit for a single ungrouped list. */
  label?: string
  items: NavItem[]
}

export interface NavItemInput {
  id: string
  label: string
  href: string
  permission?: string
  adminSurface?: boolean
  superadminOnly?: boolean
  icon?: string
  badge?: NavBadge
  matchPrefix?: boolean
}

export interface NavItemResolved {
  id: string
  label: string
  href: string
  permission?: string
  adminSurface?: boolean
  superadminOnly?: boolean
  icon?: string
  badge?: NavBadge
  matchPrefix?: boolean
  visibility: NavVisibility
  reason?: string
}

// Permissions that are superadmin-only by metadata (UI_IMPLEMENTATION.md §3.5)
export const SUPERADMIN_ONLY_PERMISSIONS = new Set<string>([
  'manage_subadmins',
  'manage_permission_groups',
])

export function isSuperadminOnly(item: NavItemInput): boolean {
  if (item.superadminOnly) return true
  if (item.permission && SUPERADMIN_ONLY_PERMISSIONS.has(item.permission)) return true
  return false
}

/** Strip an optional 'app_label.' prefix so bare and qualified codenames both match. */
function bare(perm: string): string {
  const idx = perm.lastIndexOf('.')
  return idx >= 0 ? perm.slice(idx + 1) : perm
}

function canPerm(state: NavAuthState, perm?: string): boolean {
  if (!perm) return true
  if (state.user?.role === 'superadmin') return true
  const want = bare(perm)
  const granted = new Set((state.permissions ?? []).map(bare))
  if (want === 'view_tickets') return granted.has('view_tickets') || granted.has('manage_tickets')
  if (want === 'view_employers' || want === 'view_employees') return granted.has(want) || granted.has('view_users')
  return granted.has(want)
}

export function canPartially(item: NavItemInput, auth: NavAuthState): boolean {
  // An admin surface is partially visible to authenticated subadmins/admins
  // even when a specific permission is missing.
  if (!item.adminSurface) return false
  if (!auth.user) return false
  return auth.user.role === 'subadmin' || auth.user.role === 'superadmin'
}

export function whoCanGrant(item: NavItemInput): string {
  return `${item.label} requires ${item.permission ?? 'permission'} — request from superadmin`
}

function resolveFlat(items: NavItemInput[], auth: NavAuthState): NavItemResolved[] {
  return items.map((item) => {
    if (isSuperadminOnly(item) && auth.user?.role !== 'superadmin') {
      return { ...item, visibility: 'HIDE' as NavVisibility }
    }
    if (!item.permission) {
      return { ...item, visibility: 'SHOW' as NavVisibility }
    }
    if (auth.user?.role === 'superadmin') {
      const badge: NavBadge | undefined = isSuperadminOnly(item) ? 'SUPERADMIN-BADGED' : undefined
      return { ...item, visibility: 'SHOW' as NavVisibility, badge }
    }
    if (canPerm(auth, item.permission)) {
      return { ...item, visibility: 'SHOW' as NavVisibility }
    }
    if (item.adminSurface && canPartially(item, auth)) {
      return {
        ...item,
        visibility: 'DISABLED-WITH-REASON' as NavVisibility,
        reason: whoCanGrant(item),
      }
    }
    return { ...item, visibility: 'HIDE' as NavVisibility }
  })
}

function item(
  id: string,
  label: string,
  href: string,
  icon: string,
  extra: Partial<NavItem> = {},
): NavItem {
  return { id, label, href, icon, ...extra }
}

function employeeNav(): NavGroup[] {
  const base = '/employee'
  return [
    {
      items: [
        item('dashboard', 'Dashboard', base, 'home', { matchPrefix: false }),
        item('profile', 'Profile', `${base}/profile`, 'user'),
        item('upload-cv', 'Upload CV', `${base}/upload-cv`, 'file'),
        item('review-cv', 'Review CV', `${base}/review-confirm`, 'scroll'),
        item('cv-versions', 'CV Versions', `${base}/cv-versions`, 'layers'),
        item('preferences', 'Preferences', `${base}/preferences`, 'settings'),
        item('support', 'Support', `${base}/support`, 'life'),
        item('settings', 'Settings', `${base}/settings`, 'lock'),
      ],
    },
  ]
}

function employerNav(): NavGroup[] {
  const base = '/employer'
  return [
    {
      items: [
        item('dashboard', 'Dashboard', base, 'home', { matchPrefix: false }),
        item('search', 'Search Candidates', `${base}/search`, 'search'),
        item('cart', 'Cart', `${base}/cart`, 'cart'),
        item('purchases', 'Purchases', `${base}/purchases`, 'brief'),
        item('orders', 'Orders', `${base}/orders`, 'scroll'),
        item('downloads', 'Downloads', `${base}/downloads`, 'dl'),
        item('company', 'Company', `${base}/company`, 'grid'),
        item('support', 'Support', `${base}/support`, 'life'),
        item('settings', 'Settings', `${base}/settings`, 'settings'),
      ],
    },
  ]
}

function adminNav(state: NavAuthState): NavGroup[] {
  const base = '/admin'
  const groups: NavGroup[] = [
    {
      label: 'Overview',
      items: [item('dashboard', 'Dashboard', base, 'chart', { matchPrefix: false })],
    },
    {
      label: 'People',
      items: [
        item('users', 'Users', `${base}/users`, 'users', { permission: 'view_users' }),
        item('subadmins', 'Subadmins', `${base}/subadmins`, 'shield', { permission: 'manage_subadmins' }),
        item('groups', 'Groups', `${base}/groups`, 'key', { permission: 'manage_permission_groups' }),
      ],
    },
    {
      label: 'Catalogue',
      items: [
        item('categories', 'Categories', `${base}/categories`, 'layers', { permission: 'manage_categories' }),
        item('skills', 'Skills', `${base}/skills`, 'tag', { permission: 'manage_categories' }),
        item('prices', 'Prices', `${base}/prices`, 'tag', { permission: 'manage_profile_prices' }),
      ],
    },
    {
      label: 'Operations',
      items: [
        item('orders', 'Orders', `${base}/orders`, 'scroll', { permission: 'view_orders' }),
        item('payments', 'Payments', `${base}/payments`, 'tag', { permission: 'view_payments' }),
        item('purchases', 'Purchases', `${base}/purchases`, 'brief', { permission: 'view_purchases' }),
        item('downloads', 'Downloads', `${base}/downloads`, 'dl', { permission: 'view_downloads' }),
        item('employers', 'Employers', `${base}/employers`, 'users', { permission: 'view_employers' }),
        item('employees', 'Employees', `${base}/employees`, 'user', { permission: 'view_employees' }),
        item('refunds', 'Refunds', `${base}/refunds`, 'lock', { permission: 'manage_refunds' }),
        item('tickets', 'Tickets', `${base}/tickets`, 'life', { permission: 'view_tickets' }),
      ],
    },
    {
      label: 'System',
      items: [
        item('audit', 'Audit', `${base}/audit`, 'scroll', { permission: 'view_audit_logs' }),
        item('settings', 'Settings', `${base}/settings`, 'settings', { permission: 'manage_platform_settings' }),
        item('access', 'Your access', `${base}/access`, 'key'),
      ],
    },
  ]

  // Superadmins see every route, with sensitive administration entries marked.
  if (state.user?.role === 'superadmin') {
    return groups.map((g) => ({
      ...g,
      items: g.items.map((it) => isSuperadminOnly(it) ? { ...it, badge: 'Superadmin' } : it),
    }))
  }

  // Subadmins see the admin surface and the exact permission needed for each
  // unavailable section. This is navigation UX only; APIs enforce access.
  return groups
    .map((g) => ({
      ...g,
      items: g.items
        .filter((it) => !isSuperadminOnly(it))
        .map((it) => canPerm(state, it.permission)
          ? it
          : { ...it, disabled: true, reason: whoCanGrant(it) }),
    }))
    .filter((g) => g.items.length > 0)
}

export function buildNav(state: NavAuthState): NavGroup[]
export function buildNav(items: NavItemInput[], auth: NavAuthState): NavItemResolved[]
export function buildNav(
  stateOrItems: NavAuthState | NavItemInput[],
  auth?: NavAuthState,
): NavGroup[] | NavItemResolved[] {
  if (Array.isArray(stateOrItems)) {
    return resolveFlat(stateOrItems, auth ?? { user: null, permissions: [] })
  }
  const state = stateOrItems
  const role = state.user?.role
  if (role === 'employee') return employeeNav()
  if (role === 'employer') return employerNav()
  if (role === 'subadmin' || role === 'superadmin') return adminNav(state)
  return []
}

export function filterVisible(items: NavItemResolved[]): NavItemResolved[] {
  return items.filter((i) => i.visibility !== 'HIDE')
}
