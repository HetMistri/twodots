import { useParams } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import { discoveryApi } from '../../features/discovery/api'
import { purchasesApi } from '../../features/purchases/api'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'
import { EntitlementBadge } from '../../components/domain/EntitlementBadge'
import { Button } from '../../components/ui/Button'

export default function CandidateFull() {
  const { id } = useParams()
  const { data, isLoading, isError } = useQuery({
    queryKey: ['discovery', 'full', id],
    queryFn: () => discoveryApi.full(id!),
    enabled: !!id,
    retry: false,
  })
  const downloadMut = useMutation({
    mutationFn: () => purchasesApi.downloadCv(id!),
    onSuccess: (res) => {
      if (res?.url) window.open(res.url, '_blank', 'noopener')
    },
  })

  if (isLoading) return <LoadingState />
  if (isError || !data) return <ErrorState message="Not found" />
  return (
    <div>
      <EntitlementBadge entitled />
      <h2>{data.full_name}</h2>
      <p>{data.email}</p>
      <p>{data.phone}</p>
      <p>{data.headline}</p>
      <Button onClick={() => downloadMut.mutate()} disabled={downloadMut.isPending}>
        {downloadMut.isPending ? 'Preparing…' : 'Download CV'}
      </Button>
      {downloadMut.isError && <p role="alert">CV not available</p>}
    </div>
  )
}