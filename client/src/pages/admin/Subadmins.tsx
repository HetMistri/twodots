import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { adminApi } from '../../features/admin/api'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'

function normalize<T>(d: unknown): T[] {
  if (Array.isArray(d)) return d as T[]
  const o = d as { items?: T[]; results?: T[] } | null
  return o?.items ?? o?.results ?? []
}

export default function Subadmins() {
  const auth = useAuth()
  const canView = auth.can('manage_subadmins') || auth.hasRole('superadmin')
  const q = useQuery({ queryKey: ['admin', 'subadmins'], queryFn: adminApi.subadmins, enabled: canView })

  if (!canView) {
    return <div className="disabled-with-reason"><span className="lock">🔒</span><p>Subadmins requires manage_subadmins</p></div>
  }

  const items = normalize<Record<string, unknown>>(q.data)

  return (
    <div>
      <h1>Subadmins</h1>
      {q.isLoading ? <LoadingState /> : q.isError ? <ErrorState /> :
        items.length === 0 ? <EmptyState /> :
        <table>
          <caption>Subadmins</caption>
          <thead><tr><th>ID</th></tr></thead>
          <tbody>
            {items.map((row, i) => (
              <tr key={String(row.id ?? i)}>
                <td>{String(row.id ?? '')}</td>
              </tr>
            ))}
          </tbody>
        </table>
      }
    </div>
  )
}
