import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../lib/auth/AuthContext'
import { LoadingState } from '../components/ui/StateViews'
import type { ReactElement } from 'react'

export function RequireAuth({ role, perm }: { role?: string | string[]; perm?: string }): ReactElement {
  const auth = useAuth()
  const location = useLocation()
  if (auth.status === 'loading') return <LoadingState />
  if (auth.status === 'unauthenticated') {
    const next = `${location.pathname}${location.search}`
    return <Navigate to={`/login?next=${encodeURIComponent(next)}`} replace />
  }
  if (role && !(Array.isArray(role) ? role.some((r) => auth.hasRole(r as never)) : auth.hasRole(role as never))) return <Navigate to="/forbidden" replace />
  if (perm && !auth.can(perm)) return <Navigate to="/forbidden" replace />
  return <Outlet />
}
