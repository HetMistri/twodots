import { Link, useLocation } from 'react-router-dom'
import type { LucideIcon } from 'lucide-react'
import {
  BarChart3,
  Briefcase,
  Download,
  FileText,
  Home,
  KeyRound,
  Layers,
  LayoutGrid,
  LifeBuoy,
  Lock,
  ScrollText,
  Search,
  Settings,
  Shield,
  ShoppingCart,
  Tag,
  User,
  Users,
} from 'lucide-react'
import type { NavGroup, NavItem, NavItemResolved } from '../../lib/auth/nav-builder'

const ICON_MAP: Record<string, LucideIcon> = {
  home: Home,
  user: User,
  search: Search,
  cart: ShoppingCart,
  dl: Download,
  file: FileText,
  settings: Settings,
  shield: Shield,
  life: LifeBuoy,
  chart: BarChart3,
  tag: Tag,
  lock: Lock,
  grid: LayoutGrid,
  layers: Layers,
  key: KeyRound,
  users: Users,
  brief: Briefcase,
  scroll: ScrollText,
}

export interface SideNavProps {
  /** Frozen grouped shape (preferred). */
  groups?: NavGroup[]
  /** Legacy flat shape: resolved items, HIDE entries skipped. */
  items?: NavItemResolved[]
  className?: string
}

function isActive(pathname: string, item: NavItem): boolean {
  if (pathname === item.href) return true
  if (item.matchPrefix === false) return false
  return pathname.startsWith(`${item.href}/`)
}

function NavEntry({ item, pathname }: { item: NavItem; pathname: string }) {
  const Icon = item.icon ? ICON_MAP[item.icon] : undefined
  const iconEl = Icon ? <Icon className="ic" aria-hidden="true" /> : null
  const badgeEl = item.badge ? <span className="cnt">{item.badge}</span> : null

  if (item.disabled) {
    return (
      <span className="snav snav-disabled" aria-disabled="true">
        {iconEl}
        <span className="snav-label">
          {item.label}
          {item.reason ? <small>{item.reason}</small> : null}
        </span>
        {badgeEl}
      </span>
    )
  }

  return (
    <Link
      to={item.href}
      className="snav"
      aria-current={isActive(pathname, item) ? 'page' : undefined}
    >
      {iconEl}
      {item.label}
      {badgeEl}
    </Link>
  )
}

export function SideNav({ groups, items, className }: SideNavProps) {
  const { pathname } = useLocation()

  const resolvedGroups: NavGroup[] = groups ?? [
    {
      items: (items ?? [])
        .filter((i) => i.visibility !== 'HIDE')
        .map((i) => ({
          id: i.id,
          label: i.label,
          href: i.href,
          icon: i.icon,
          badge: i.badge,
          matchPrefix: i.matchPrefix,
          permission: i.permission,
          disabled: i.visibility === 'DISABLED-WITH-REASON',
          reason: i.reason,
        })),
    },
  ]

  return (
    <nav aria-label="Primary" className={className}>
      {resolvedGroups.map((group, gi) => (
        <div key={group.label ?? `group-${gi}`}>
          {group.label ? <p className="grp">{group.label}</p> : null}
          {group.items.map((item) => (
            <NavEntry key={item.id} item={item} pathname={pathname} />
          ))}
        </div>
      ))}
    </nav>
  )
}

export default SideNav
