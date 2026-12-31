import { describe, it, expect } from 'vitest'
import { normalizePermission, normalizePermissions, hasRole, can } from '../../src/lib/auth/can'

describe('can', () => {
  it('normalizePermission strips app label', () => {
    expect(normalizePermission('accounts.manage_users')).toBe('manage_users')
    expect(normalizePermission('manage_users')).toBe('manage_users')
  })
  it('normalizePermissions dedupes', () => {
    expect(normalizePermissions(['a.b', 'b', 'a.b'])).toEqual(['b'])
  })
  it('hasRole', () => {
    const s: any = { user: { role: 'employer' } }
    expect(hasRole(s, 'employer')).toBe(true)
    expect(hasRole(s, ['employee', 'employer'])).toBe(true)
    expect(hasRole({ user: null }, 'employer')).toBe(false)
  })
  it('superadmin passes all', () => {
    const s: any = { user: { role: 'superadmin' }, permissions: [] }
    expect(can(s, 'anything')).toBe(true)
  })
  it('normal user permission check', () => {
    const s: any = { user: { role: 'subadmin' }, permissions: ['accounts.manage_users'] }
    expect(can(s, 'manage_users')).toBe(true)
    expect(can(s, 'delete_users')).toBe(false)
  })
})
