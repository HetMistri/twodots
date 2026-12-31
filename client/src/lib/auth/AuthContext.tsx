import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { apiClient, resetCsrf } from '../api/client'
import { isApiError } from '../api/errors'
import { can as canFn, hasRole as hasRoleFn, normalizePermissions } from './can'
import type { AuthState, AuthUser, Role } from './can'

export interface SessionData {
  user: AuthUser
  permissions: string[]
}

interface AuthContextValue extends AuthState {
  can: (perm: string) => boolean
  hasRole: (role: Role) => boolean
  refresh: () => Promise<void>
  login: (data: SessionData) => void
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

function toState(data: SessionData): AuthState {
  const permissions = normalizePermissions(data.permissions ?? data.user?.permissions)
  return {
    user: { ...data.user, permissions },
    permissions,
    status: 'authenticated',
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({ user: null, permissions: [], status: 'loading' })

  const refresh = useCallback(async () => {
    try {
      const data = await apiClient.get<SessionData>('/v1/auth/me')
      setState(toState(data))
    } catch (err) {
      // 401 (unauthenticated) and 403 both mean "no usable session" here.
      // Never redirect from the data layer; guards render the redirect.
      if (isApiError(err) && err.status !== 401 && err.status !== 403) {
        // Transient failures still settle to unauthenticated rather than
        // leaving the app stuck on the loading skeleton.
      }
      setState({ user: null, permissions: [], status: 'unauthenticated' })
    }
  }, [])

  useEffect(() => {
    void refresh()
  }, [refresh])

  const login = useCallback((data: SessionData) => {
    setState(toState(data))
  }, [])

  const logout = useCallback(async () => {
    try {
      await apiClient.post('/v1/auth/logout')
    } catch {
      // Clear local state regardless; the session cookie may already be gone.
    }
    resetCsrf()
    setState({ user: null, permissions: [], status: 'unauthenticated' })
  }, [])

  const value: AuthContextValue = {
    ...state,
    can: (perm: string) => canFn(state, perm),
    hasRole: (role: Role) => hasRoleFn(state, role),
    refresh,
    login,
    logout,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
