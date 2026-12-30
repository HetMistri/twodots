import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { adminApi } from '../../features/admin/api'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'

function normalize<T>(d: unknown): T[] {
  if (Array.isArray(d)) return d as T[]
  const o = d as { items?: T[]; results?: T[] } | null
  return o?.items ?? o?.results ?? []
}

export default function Users() {
  const auth = useAuth()
  const canView = auth.can('manage_users') || auth.hasRole('superadmin')
  const q = useQuery({ queryKey: ['admin', 'users'], queryFn: adminApi.users, enabled: canView })

  if (!canView) {
    return <div className="disabled-with-reason"><span className="lock">🔒</span><p>User management requires manage_users</p></div>
  }
  const items = normalize<Record<string, unknown>>(q.data)

  return (
    <div>
      <h1>Users</h1>
      {q.isLoading ? <LoadingState /> : q.isError ? <ErrorState /> :
        items.length === 0 ? <EmptyState /> :
        <table>
          <caption>Users</caption>
          <thead><tr><th>ID</th><th>Email</th><th>Role</th></tr></thead>
          <tbody>
            {items.map((u, i) => (
              <tr key={String(u.id ?? i)}>
                <td>{String(u.id ?? '')}</td>
                <td>{String(u.email ?? '')}</td>
                <td>{String(u.role ?? '')}</td>
              </tr>
            ))}
          </tbody>
        </table>
      }
    </div>
  )
}
