import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'
import { adminApi, errorMessage, formatDateTime, LockedBlock, PageHead } from './shared'

export default function Employers() {
  const auth = useAuth()
  const canView = auth.can('view_users') || auth.can('view_employers')
  const canOpenFullUserRecord = auth.can('view_users')
  const q = useQuery({
    queryKey: ['admin', 'users', 'employer'],
    queryFn: () => adminApi.users({ role: 'employer' }),
    enabled: canView,
  })

  return (
    <div className="page">
      <PageHead title="Employers" sub="Employer accounts. Select a row to open the full user record." />
      {!canView ? (
        <LockedBlock perm="view_employers" />
      ) : q.isLoading ? (
        <LoadingState />
      ) : q.isError ? (
        <ErrorState message={errorMessage(q.error)} />
      ) : !q.data || q.data.length === 0 ? (
        <EmptyState />
      ) : (
        <div className="tblwrap">
          <table>
            <caption>Employers</caption>
            <thead>
              <tr>
                <th>Name</th>
                <th>Email</th>
                <th>Company</th>
                <th>Status</th>
                <th>Joined</th>
                <th>Last login</th>
                <th aria-label="Actions" />
              </tr>
            </thead>
            <tbody>
              {q.data.map((u) => (
                <tr key={u.id}>
                  <td>{u.full_name || '—'}</td>
                  <td>{u.email}</td>
                  <td>{u.company_name || '—'}</td>
                  <td>
                    <span className={u.is_active ? 'badge b-ok' : 'badge b-err'}>{u.is_active ? 'Active' : 'Inactive'}</span>
                  </td>
                  <td>{formatDateTime(u.date_joined)}</td>
                  <td>{u.last_login ? formatDateTime(u.last_login) : 'Never'}</td>
                  <td>{canOpenFullUserRecord ? <Link className="btn ghost sm" to={`/admin/users/${u.id}`}>View</Link> : <span className="cap">Limited access</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
