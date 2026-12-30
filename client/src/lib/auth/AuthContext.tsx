import { createContext, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { apiClient } from '../api/client'
import { can as canFn, hasRole as hasRoleFn } from './can'
import type { AuthState, Role } from './can'

interface AuthContextValue extends AuthState {
  can: (perm: string) => boolean
  hasRole: (role: Role) => boolean
  refresh: () => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<AuthState>({ user: null, permissions: [], status: 'loading' })

  const refresh = async () => {
    try {
      const data = await apiClient.get<{ user: AuthState['user']; permissions: string[] }>('/v1/auth/me')
      setState({ user: data.user, permissions: data.permissions ?? [], status: 'authenticated' })
    } catch {
      setState({ user: null, permissions: [], status: 'unauthenticated' })
    }
  }

  useEffect(() => {
    void refresh()
  }, [])

  const value: AuthContextValue = {
    ...state,
    can: (perm: string) => canFn(state, perm),
    hasRole: (role) => hasRoleFn(state, role as never),
    refresh,
    logout: async () => {
      try {
        await apiClient.post('/v1/auth/logout')
      } catch {
        // ignore
      }
      setState({ user: null, permissions: [], status: 'unauthenticated' })
    },
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}