import { Link, useLocation } from 'react-router-dom'

export interface BreadcrumbItem {
  label: string
  href?: string
}

export interface BreadcrumbsProps {
  /** Explicit items. When omitted, crumbs are derived from the current path. */
  items?: BreadcrumbItem[]
}

const SEGMENT_LABELS: Record<string, string> = {
  employee: 'Employee',
  employer: 'Employer',
  admin: 'Admin',
  tickets: 'Tickets',
  mine: 'My tickets',
  dashboard: 'Dashboard',
  profile: 'Profile',
  'upload-cv': 'Upload CV',
  'review-confirm': 'Review CV',
  'cv-versions': 'CV Versions',
  preferences: 'Preferences',
  support: 'Support',
  settings: 'Settings',
  search: 'Search Candidates',
  candidates: 'Candidates',
  preview: 'Preview',
  cart: 'Cart',
  checkout: 'Checkout',
  purchases: 'Purchases',
  orders: 'Orders',
  downloads: 'Downloads',
  company: 'Company',
  users: 'Users',
  subadmins: 'Subadmins',
  groups: 'Groups',
  categories: 'Categories',
  skills: 'Skills',
  prices: 'Prices',
  payments: 'Payments',
  employers: 'Employers',
  employees: 'Employees',
  refunds: 'Refunds',
  audit: 'Audit',
}

function isIdSegment(seg: string): boolean {
  return /^\d+$/.test(seg) || /^[0-9a-f]{8}-[0-9a-f-]{27,}$/i.test(seg)
}

function deriveItems(pathname: string): BreadcrumbItem[] {
  const segments = pathname.split('/').filter(Boolean)
  if (segments.length === 0) return []
  // Candidate previews are reached from search results; expose that route context
  // instead of leaking the implementation route's "candidates/:id/preview" shape.
  if (segments[0] === 'employer' && segments[1] === 'candidates' && segments[2] && segments[3] === 'preview') {
    return [
      { label: 'Employer', href: '/employer' },
      { label: 'Search', href: '/employer/search' },
      { label: `Candidate ${segments[2]}` },
    ]
  }
  const items: BreadcrumbItem[] = []
  let href = ''
  segments.forEach((seg, i) => {
    href += `/${seg}`
    const isLast = i === segments.length - 1
    // A bare role root (/employee, /employer, /admin) is that section's dashboard.
    const label =
      isLast && i === 0 && (seg === 'employee' || seg === 'employer' || seg === 'admin')
        ? 'Dashboard'
        : (SEGMENT_LABELS[seg] ?? (isIdSegment(seg) ? 'Details' : seg.replace(/-/g, ' ')))
    items.push({ label: label.charAt(0).toUpperCase() + label.slice(1), href: isLast ? undefined : href })
  })
  return items
}

export function Breadcrumbs({ items: itemsProp }: BreadcrumbsProps) {
  const location = useLocation()
  const items = itemsProp ?? deriveItems(location.pathname)
  if (items.length === 0) return null

  return (
    <nav className="crumb" aria-label="Breadcrumb">
      {items.map((it, i) => {
        const isLast = i === items.length - 1
        return (
          <span key={`${it.label}-${i}`}>
            {i > 0 ? <span aria-hidden="true"> / </span> : null}
            {isLast || !it.href ? (
              <b aria-current={isLast ? 'page' : undefined}>{it.label}</b>
            ) : (
              <Link to={it.href}>{it.label}</Link>
            )}
          </span>
        )
      })}
    </nav>
  )
}

export default Breadcrumbs
