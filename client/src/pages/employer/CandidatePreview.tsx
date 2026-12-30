import { useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { discoveryApi } from '../../features/discovery/api'
import { CandidateCard } from '../../components/domain/CandidateCard'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'

export default function CandidatePreview() {
  const { id } = useParams()
  const { data, isLoading, isError } = useQuery({
    queryKey: ['discovery', 'preview', id],
    queryFn: () => discoveryApi.preview(id!),
    enabled: !!id,
  })
  if (isLoading) return <LoadingState />
  if (isError || !data) return <ErrorState message="Not found" />
  return <CandidateCard c={data} />
}