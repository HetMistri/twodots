import { useQuery } from '@tanstack/react-query'
import { LoadingState, ErrorState, EmptyState } from '../../components/ui/StateViews'
import { purchasesApi } from '../../features/purchases/api'

export default function Downloads() {
  const { data, isLoading, isError } = useQuery({ queryKey: ['downloads'], queryFn: () => purchasesApi.downloads() })
  if (isLoading) return <LoadingState />
  if (isError || !data) return <ErrorState />
  if (data.length === 0) return <EmptyState />
  return (
    <div>
      <h1>Downloads</h1>
      <ul>
        {data.map((d) => (
          <li key={d.id}>{d.filename ?? 'CV'} — {new Date(d.downloaded_at).toLocaleString()}</li>
        ))}
      </ul>
    </div>
  )
}