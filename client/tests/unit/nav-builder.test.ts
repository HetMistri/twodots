import { describe, expect, it } from 'vitest'
import { buildNav } from '../../src/lib/auth/nav-builder'
import type { NavGroup } from '../../src/lib/auth/nav-builder'

function allItems(groups: NavGroup[]) {
  return groups.flatMap((group) => group.items)
}

describe('admin navigation permissions', () => {
  it('shows assigned subadmin routes and explains unassigned routes', () => {
    const items = allItems(buildNav({
      user: { role: 'subadmin' },
      permissions: [
        'accounts.view_users',
        'tickets.view_tickets',
        'accounts.manage_users',
        'accounts.export_user_data',
        'accounts.manage_subadmins',
        'accounts.manage_permission_groups',
      ],
    }))

    expect(items.find((item) => item.id === 'users')?.disabled).toBeUndefined()
    expect(items.find((item) => item.id === 'orders')).toMatchObject({ disabled: true })
    expect(items.find((item) => item.id === 'orders')?.reason).toContain('view_orders')
    expect(items.some((item) => item.id === 'groups' || item.id === 'subadmins')).toBe(false)
  })

  it('shows all routes to superadmins and marks superadmin-only routes', () => {
    const items = allItems(buildNav({ user: { role: 'superadmin' }, permissions: [] }))

    expect(items.every((item) => !item.disabled)).toBe(true)
    expect(items.find((item) => item.id === 'groups')?.badge).toBe('Superadmin')
    expect(items.find((item) => item.id === 'subadmins')?.badge).toBe('Superadmin')
    expect(items.some((item) => item.id === 'access')).toBe(true)
  })

  it('treats ticket management as sufficient access to the staff ticket queue', () => {
    const tickets = allItems(buildNav({ user: { role: 'subadmin' }, permissions: ['tickets.manage_tickets'] }))
      .find((item) => item.id === 'tickets')
    expect(tickets?.disabled).toBeUndefined()
  })

  it('uses role-scoped employee and employer permissions while preserving broad user access', () => {
    const items = allItems(buildNav({
      user: { role: 'subadmin' },
      permissions: ['employees.view_employees'],
    }))

    expect(items.find((item) => item.id === 'employees')?.disabled).toBeUndefined()
    expect(items.find((item) => item.id === 'employers')).toMatchObject({ disabled: true })
    expect(items.find((item) => item.id === 'users')).toMatchObject({ disabled: true })
  })

  it('does not put admin navigation under employee roles', () => {
    const groups = buildNav({ user: { role: 'employee' }, permissions: ['view_users'] })
    expect(allItems(groups).some((item) => item.href.startsWith('/admin'))).toBe(false)
  })
})
