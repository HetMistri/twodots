import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { adminApi } from '../../features/admin/api'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'

export default function Dashboard() {
  const auth = useAuth()
  const isSuper = auth.hasRole('superadmin')
  const q = useQuery({ queryKey: ['admin', 'dashboard'], queryFn: adminApi.dashboard })

  return (
    <div>
      <h1>Admin dashboard</h1>
      <p>{isSuper ? 'Superadmin' : 'Subadmin'} view</p>
      {q.isLoading ? <LoadingState /> : q.isError ? <ErrorState /> : (
        <pre>{JSON.stringify(q.data ?? {}, null, 2)}</pre>
      )}
    </div>
  )
}
