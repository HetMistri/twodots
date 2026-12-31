import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { LogOut, X } from 'lucide-react'
import { SideNav } from '../components/ui/SideNav'
import { TopBar } from '../components/ui/TopBar'
import { Breadcrumbs } from '../components/ui/Breadcrumbs'
import { buildNav } from '../lib/auth/nav-builder'
import type { NavGroup, NavItemResolved } from '../lib/auth/nav-builder'
import { useAuth } from '../lib/auth/AuthContext'

function initialsFor(user: { full_name?: string | null; email?: string } | null): string {
  const name = user?.full_name?.trim()
  if (name) {
    const parts = name.split(/\s+/).filter(Boolean)
    if (parts.length >= 2) return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
    return parts[0].slice(0, 2).toUpperCase()
  }
  const email = user?.email?.trim()
  if (email) {
    const local = email.split('@')[0].replace(/[^A-Za-z0-9 ]/g, ' ')
    const parts = local.split(/[\s._-]+/).filter(Boolean)
    if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase()
    return (parts[0] ?? '?').slice(0, 2).toUpperCase()
  }
  return '?'
}

function titleForPath(pathname: string, groups: NavGroup[]): string {
  const items = groups.flatMap((g) => g.items)
  const exact = items.find((i) => i.href === pathname)
  if (exact) return exact.label
  const prefixMatches = items
    .filter((i) => i.matchPrefix !== false && pathname.startsWith(`${i.href}/`))
    .sort((a, b) => b.href.length - a.href.length)
  if (prefixMatches.length > 0) return prefixMatches[0].label
  return 'Twodots'
}

/**
 * Authenticated route layout (FE-SHELL-002): .shell > .side + .main,
 * mobile drawer (.side.open + .scrim), TopBar with avatar/logout,
 * Breadcrumbs + Outlet. No notification bell (frozen rule).
 */
export function AppShellLayout() {
  const auth = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [navOpen, setNavOpen] = useState(false)

  useEffect(() => {
    setNavOpen(false)
  }, [location.pathname])

  useEffect(() => {
    if (!navOpen) return

    const previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null
    const navigation = document.getElementById('primary-navigation')
    const firstControl = navigation?.querySelector<HTMLElement>('a[href], button:not([disabled])')
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    firstControl?.focus()

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setNavOpen(false)
        return
      }
      if (event.key !== 'Tab' || !navigation) return
      const focusable = Array.from(
        navigation.querySelectorAll<HTMLElement>('a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])'),
      ).filter((element) => element.getClientRects().length > 0)
      const first = focusable[0]
      const last = focusable.at(-1)
      if (!first || !last) return
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault()
        last.focus()
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault()
        first.focus()
      }
    }
    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('keydown', onKeyDown)
      document.body.style.overflow = previousOverflow
      previousFocus?.focus()
    }
  }, [navOpen])

  const user = auth.user as { role: string; full_name?: string | null; email?: string } | null
  const role = user?.role ?? ''
  const groups = buildNav({ user: auth.user, permissions: auth.permissions })
  const title = titleForPath(location.pathname, groups)
  const roleLabel = role ? role.charAt(0).toUpperCase() + role.slice(1) : ''

  const handleLogout = async () => {
    await auth.logout()
    navigate('/login')
  }

  return (
    <div className="shell">
      {navOpen ? (
        <button className="scrim" type="button" aria-label="Close navigation" onClick={() => setNavOpen(false)} />
      ) : null}
      <aside
        id="primary-navigation"
        className={`side${navOpen ? ' open' : ''}`}
        aria-label={`${roleLabel} navigation`}
        role={navOpen ? 'dialog' : undefined}
        aria-modal={navOpen ? true : undefined}
      >
        <div className="brand">
          <span className="logo-mark" aria-hidden="true">2</span>
          <span>
            <b>2·Twodots</b>
            <small>{roleLabel}</small>
          </span>
          <button
            className="drawer-close"
            type="button"
            aria-label="Close navigation"
            onClick={() => setNavOpen(false)}
          >
            <X className="ic" aria-hidden="true" />
          </button>
        </div>
        <span className="rolechip" style={{ alignSelf: 'flex-start', margin: '0 0 8px 8px' }}>
          {roleLabel}
        </span>
        <SideNav groups={groups} />
        <div className="foot">
          <button type="button" className="snav" onClick={() => void handleLogout()}>
            <LogOut className="ic" aria-hidden="true" />
            Log out
          </button>
          {role === 'superadmin' ? (
            <p style={{ marginTop: 10 }}>
              <span className="rolechip">Superadmin</span>
            </p>
          ) : null}
        </div>
      </aside>
      <div className="main">
        <TopBar
          title={title}
          onMenuClick={() => setNavOpen((v) => !v)}
          menuExpanded={navOpen}
          menuControls="primary-navigation"
        >
          <span className="avatar" aria-hidden="true" title={user?.full_name ?? user?.email ?? undefined}>
            {initialsFor(user)}
          </span>
        </TopBar>
        <main className="shell-page">
          <Breadcrumbs />
          <Outlet />
        </main>
      </div>
    </div>
  )
}

export interface AppShellProps {
  children: ReactNode
  navItems?: NavItemResolved[]
}

/** Legacy standalone shell (children instead of Outlet). The router uses AppShellLayout. */
export function AppShell({ children, navItems }: AppShellProps) {
  return (
    <div className="shell">
      {navItems ? (
        <aside className="side">
          <SideNav items={navItems} />
        </aside>
      ) : null}
      <div className="main">{children}</div>
    </div>
  )
}
