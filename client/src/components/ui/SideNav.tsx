import type { NavItemResolved } from '../../lib/auth/nav-builder'

export interface SideNavProps {
  items: NavItemResolved[]
  className?: string
}

export function SideNav({ items, className }: SideNavProps) {
  return (
    <nav className={className} aria-label="Primary">
      <ul>
        {items.map((item) => {
          if (item.visibility === 'HIDE') return null
          const disabled = item.visibility === 'DISABLED-WITH-REASON'
          return (
            <li key={item.id}>
              {disabled ? (
                <span aria-disabled="true" title={item.reason}>
                  {item.label}
                  {item.reason ? <small> — {item.reason}</small> : null}
                </span>
              ) : (
                <a href={item.href}>
                  {item.label}
                  {item.badge ? <span className="badge badge-superadmin">{item.badge}</span> : null}
                </a>
              )}
            </li>
          )
        })}
      </ul>
    </nav>
  )
}

export default SideNav
