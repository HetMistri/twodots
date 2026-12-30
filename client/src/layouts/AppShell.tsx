import type { ReactNode } from 'react'
import { SideNav } from '../components/ui/SideNav'
import type { NavItemResolved } from '../lib/auth/nav-builder'

export interface AppShellProps {
  children: ReactNode
  navItems?: NavItemResolved[]
}

export function AppShell({ children, navItems }: AppShellProps) {
  return (
    <div className="app-shell">
      {navItems ? <SideNav items={navItems} /> : null}
      <main>{children}</main>
    </div>
  )
}
