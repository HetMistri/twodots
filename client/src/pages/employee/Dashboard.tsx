import { useEffect, useState } from 'react'
import { employeeApi } from '../../features/employee/api'
import { LoadingState, ErrorState, EmptyState } from '../../components/ui/StateViews'
import type { DashboardData } from '../../features/employee/types'

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    employeeApi.dashboard().then(setData).catch((e) => setErr(String(e))).finally(() => setLoading(false))
  }, [])
  if (loading) return <LoadingState />
  if (err) return <ErrorState message={err} />
  if (!data) return <EmptyState />
  return (
    <div>
      <h1>Dashboard</h1>
      <p>Next step: {data.next_step ?? 'Complete your profile'}</p>
      {!data.profile_complete && <p>Profile incomplete</p>}
      {!data.has_cv && <p>No CV uploaded</p>}
    </div>
  )
}