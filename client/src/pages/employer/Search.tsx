import { useQuery } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'
import { useState } from 'react'
import { discoveryApi } from '../../features/discovery/api'
import type { CandidateListFilters } from '../../features/discovery/types'
import { CandidateCard } from '../../components/domain/CandidateCard'
import { SearchBar } from '../../components/ui/SearchBar'
import { FilterPanel } from '../../components/ui/FilterPanel'
import { FilterChip } from '../../components/ui/FilterChip'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'

function filtersFromParams(sp: URLSearchParams): CandidateListFilters {
  const em = sp.get('experience_months')
  return {
    keyword: sp.get('keyword') ?? undefined,
    category: sp.get('category') ?? undefined,
    subcategory: sp.get('subcategory') ?? undefined,
    city: sp.get('city') ?? undefined,
    experience_months: em ? Number(em) : undefined,
  }
}

export default function Search() {
  const [sp, setSp] = useSearchParams()
  const filters = filtersFromParams(sp)
  const page = Number(sp.get('page') ?? '1')
  const [view, setView] = useState<'grid' | 'list'>('grid')

  const { data, isLoading, isError } = useQuery({
    queryKey: ['discovery', 'candidates', filters, page],
    queryFn: () => discoveryApi.candidates(filters, page),
  })

  const update = (next: CandidateListFilters) => {
    const params = new URLSearchParams(sp)
    Object.entries(next).forEach(([k, v]) => {
      if (v === undefined || v === null || v === '') params.delete(k)
      else params.set(k, String(v))
    })
    setSp(params)
  }

  if (isLoading) return <LoadingState />
  if (isError) return <ErrorState />
  const items = data?.results ?? []
  const hasFilters = Object.values(filters).some((v) => v !== undefined && v !== '')

  return (
    <div>
      <SearchBar value={filters.keyword ?? ''} onChange={(v) => update({ ...filters, keyword: v || undefined })} />
      <FilterPanel filters={filters} onChange={update} />
      <div>
        {(Object.keys(filters) as (keyof CandidateListFilters)[]).map((k) => {
          const v = filters[k]
          if (v === undefined || v === '') return null
          return <FilterChip key={k} label={`${k}: ${v}`} onRemove={() => update({ ...filters, [k]: undefined })} />
        })}
      </div>
      <button onClick={() => setView(view === 'grid' ? 'list' : 'grid')}>Toggle view: {view}</button>
      {items.length === 0 ? (
        hasFilters ? <EmptyState /> : <div>No candidates</div>
      ) : (
        <div className={view === 'grid' ? 'grid' : 'list'}>
          {items.map((c) => (
            <CandidateCard key={c.id} c={c} onAddToCart={() => {}} />
          ))}
        </div>
      )}
    </div>
  )
}