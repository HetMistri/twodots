import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../lib/auth/AuthContext'

import type { ReactElement } from 'react'

export function RequireAuth({ role, perm }: { role?: string; perm?: string }): ReactElement {
  const auth = useAuth()
  const location = useLocation()
  if (auth.status === 'loading') return <div className="skeleton" />
  if (auth.status === 'unauthenticated') {
    return <Navigate to={`/login?next=${encodeURIComponent(location.pathname)}`} replace />
  }
  if (role && !auth.hasRole(role as never)) return <Navigate to="/forbidden" replace />
  if (perm && !auth.can(perm)) return <Navigate to="/forbidden" replace />
  return <Outlet />
}