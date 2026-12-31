import { useMemo, useState } from 'react'
import { Check, Sliders, ShoppingCart } from 'lucide-react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'
import { discoveryApi } from '../../features/discovery/api'
import { apiClient } from '../../lib/api/client'
import type { FilterCandidateList } from '../../lib/types'
import { CandidateCard } from '../../components/domain/CandidateCard'
import { SearchBar } from '../../components/ui/SearchBar'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { ErrorState, LoadingState } from '../../components/ui/StateViews'
import {
  ToastView,
  errorMessage,
  normalizePage,
  useLocalToast,
  type BackendCart,
} from './shared'

const PAGE_SIZE = 20
const EMPTY_CATEGORIES: CatalogCategory[] = []

interface CatalogSubcategory {
  id: number
  name: string
  slug?: string
  category?: number
}
interface CatalogCategory {
  id: number
  name: string
  slug?: string
  subcategories?: CatalogSubcategory[]
}

function filtersFromParams(sp: URLSearchParams): FilterCandidateList {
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
  const qc = useQueryClient()
  const { toast, show, showError } = useLocalToast()
  const filters = filtersFromParams(sp)
  const page = Math.max(1, Number(sp.get('page') ?? '1') || 1)
  const view = sp.get('view') === 'list' ? 'list' : 'grid'
  const [filtersOpen, setFiltersOpen] = useState(true)

  const cartQ = useQuery({
    queryKey: ['discovery', 'cart'],
    queryFn: async () => (await discoveryApi.cart()) as unknown as BackendCart,
  })
  const inCartIds = useMemo(() => {
    const set = new Set<string>()
    for (const item of cartQ.data?.items ?? []) {
      const empId = (item as { employee?: { id?: number } }).employee?.id
      if (empId !== undefined) set.add(String(empId))
    }
    return set
  }, [cartQ.data])

  const cartCount = cartQ.data?.items?.length ?? 0

  const categoriesQ = useQuery({
    queryKey: ['catalog', 'categories'],
    queryFn: async () =>
      normalizePage<CatalogCategory>(await apiClient.get<unknown>('/v1/catalog/categories?page=1&page_size=50')).results,
  })
  const categories = categoriesQ.data ?? EMPTY_CATEGORIES

  const subcategoryOptions = useMemo<CatalogSubcategory[]>(() => {
    if (filters.category) {
      const cat = categories.find((c) => String(c.id) === filters.category)
      return cat?.subcategories ?? []
    }
    const seen = new Map<number, CatalogSubcategory>()
    for (const cat of categories) {
      for (const sub of cat.subcategories ?? []) seen.set(sub.id, sub)
    }
    return [...seen.values()]
  }, [categories, filters.category])

  const candidatesQ = useQuery({
    queryKey: ['discovery', 'candidates', filters, page],
    queryFn: () => discoveryApi.candidates(filters, page),
  })

  const addMut = useMutation({
    mutationFn: (id: number) => discoveryApi.addToCart(id),
    onSuccess: () => {
      show('Added to cart')
      void qc.invalidateQueries({ queryKey: ['discovery', 'cart'] })
    },
    onError: (err) => showError(err, 'Could not add this candidate to the cart.'),
  })

  const update = (next: FilterCandidateList, resetPage = true) => {
    const params = new URLSearchParams(sp)
    const keys: (keyof FilterCandidateList)[] = ['keyword', 'category', 'subcategory', 'city', 'experience_months']
    for (const k of keys) {
      const v = next[k]
      if (v === undefined || v === null || v === '') params.delete(k)
      else params.set(k, String(v))
    }
    if (resetPage) params.set('page', '1')
    setSp(params)
  }

  const setParam = (key: string, value: string | undefined) => {
    const params = new URLSearchParams(sp)
    if (value === undefined || value === '') params.delete(key)
    else params.set(key, value)
    params.set('page', '1')
    setSp(params)
  }

  const toggleView = () => {
    const next = view === 'grid' ? 'list' : 'grid'
    const params = new URLSearchParams(sp)
    params.set('view', next)
    setSp(params)
  }

  const clearFilters = () => {
    const params = new URLSearchParams()
    if (view !== 'grid') params.set('view', view)
    setSp(params)
  }

  const items = candidatesQ.data?.results ?? []
  const count = candidatesQ.data?.count ?? 0
  const totalPages = Math.max(1, Math.ceil(count / PAGE_SIZE))
  const hasFilters = Object.values(filters).some((v) => v !== undefined && v !== '')

  const activeChips: { key: string; label: string; clear: () => void }[] = []
  if (filters.keyword) activeChips.push({ key: 'keyword', label: `Keyword: ${filters.keyword}`, clear: () => update({ ...filters, keyword: undefined }) })
  if (filters.category) {
    const cat = categories.find((c) => String(c.id) === filters.category)
    activeChips.push({ key: 'category', label: `Category: ${cat?.name ?? filters.category}`, clear: () => update({ ...filters, category: undefined, subcategory: undefined }) })
  }
  if (filters.subcategory) {
    const sub = subcategoryOptions.find((s) => String(s.id) === filters.subcategory)
    activeChips.push({ key: 'subcategory', label: `Subcategory: ${sub?.name ?? filters.subcategory}`, clear: () => update({ ...filters, subcategory: undefined }) })
  }
  if (filters.city) activeChips.push({ key: 'city', label: `City: ${filters.city}`, clear: () => update({ ...filters, city: undefined }) })
  if (filters.experience_months !== undefined) activeChips.push({ key: 'experience_months', label: `Experience months: ${filters.experience_months}`, clear: () => update({ ...filters, experience_months: undefined }) })

  return (
    <div className="page">
      <div className="pagehead">
        <div>
          <h1>Find candidates</h1>
        </div>
        <div className="acts">
          <button type="button" className="btn sec" onClick={() => setFiltersOpen((o) => !o)}>
            <Sliders className="ic sm" /> Filters
          </button>
          <Link className="btn sec" to="/employer/cart">
            <ShoppingCart className="ic sm" /> Cart ({cartCount})
          </Link>
        </div>
      </div>
      <p className="small mut" style={{ marginBottom: '14px' }}>Results are returned in server order. Filters match exactly: keyword, category, subcategory, city, and experience in months.</p>
      <ToastView toast={toast} />

      <label className="discovery-search">
        <span className="sr">Search candidates</span>
        <SearchBar value={filters.keyword ?? ''} onChange={(v) => update({ ...filters, keyword: v || undefined })} />
      </label>

      <div className={filtersOpen ? 'search-layout' : ''}>
        <aside className="filters" aria-label="Candidate filters" hidden={!filtersOpen}>
          <div className="spread">
            <h4><Sliders className="ic sm" /> Filters</h4>
            <Button variant="ghost" size="sm" onClick={clearFilters}>Clear all</Button>
          </div>
            <Label htmlFor="filter-category">Category</Label>
            <select id="filter-category" className="inp" value={filters.category ?? ''} onChange={(e) => update({ ...filters, category: e.target.value || undefined, subcategory: undefined })}>
              <option value="">Any category</option>
              {categories.map((c) => <option key={c.id} value={String(c.id)}>{c.name}</option>)}
            </select>
            <Label htmlFor="filter-subcategory">Subcategory</Label>
            <select id="filter-subcategory" className="inp" value={filters.subcategory ?? ''} onChange={(e) => update({ ...filters, subcategory: e.target.value || undefined })}>
              <option value="">Any subcategory</option>
              {subcategoryOptions.map((s) => <option key={s.id} value={String(s.id)}>{s.name}</option>)}
            </select>
            <Label htmlFor="filter-city">City</Label>
            <Input id="filter-city" value={filters.city ?? ''} onChange={(e) => update({ ...filters, city: e.target.value || undefined })} placeholder="e.g. Ahmedabad" />
            <Label htmlFor="filter-experience">Experience months</Label>
            <Input id="filter-experience" type="number" min={0} value={filters.experience_months ?? ''} onChange={(e) => update({ ...filters, experience_months: e.target.value ? Number(e.target.value) : undefined })} placeholder="e.g. 24" />
            <p className="small mut">Exact months filter.</p>
            <button type="button" className="btn pri w" onClick={() => void candidatesQ.refetch()}>Show results</button>
          </aside>

        <section className="search-results" aria-label="Candidate results">
          <div className="card" style={{ padding: '14px 18px' }}>
            <div className="spread">
              <p className="small mut">{count ? `${count} candidate${count === 1 ? '' : 's'} found` : 'Candidate results'}</p>
              <div className="row">
                <span className="seg" role="group" aria-label="Results view">
                  <button type="button" aria-pressed={view === 'grid'} onClick={() => { if (view !== 'grid') toggleView() }}>Grid</button>
                  <button type="button" aria-pressed={view === 'list'} onClick={() => { if (view !== 'list') toggleView() }}>List</button>
                </span>
                {activeChips.map((chip) => (
                  <span className="chip" key={chip.key}>
                    {chip.label} <button type="button" onClick={chip.clear} aria-label={`Remove ${chip.label} filter`}>X</button>
                  </span>
                ))}
                {activeChips.length > 0 && <Button variant="ghost" size="sm" onClick={clearFilters}>Clear filters</Button>}
                <span className="badge b-neu"><Check className="ic sm" /> Server order</span>
                {candidatesQ.isFetching && !candidatesQ.isLoading && <span className="small mut" role="status">Updating…</span>}
              </div>
            </div>
          </div>

          {candidatesQ.isLoading ? (
        <div aria-busy="true"><LoadingState /></div>
      ) : candidatesQ.isError ? (
        <div>
          <ErrorState message={errorMessage(candidatesQ.error, 'Candidates could not be loaded.')} />
          <Button onClick={() => void candidatesQ.refetch()}>Retry</Button>
        </div>
      ) : items.length === 0 ? (
        <div className="empty">
          <span className="eic" aria-hidden="true">∅</span>
          <h2>{hasFilters ? 'No candidates match these filters' : 'Find your first candidate'}</h2>
          <p className="small mut" style={{ marginTop: 8 }}>{hasFilters ? 'Try a different city or experience value, or clear filters to browse all available candidates.' : 'Use the filters on the left, or browse everyone. Contact details and CVs unlock only after purchase.'}</p>
          {hasFilters ? <Button variant="secondary" onClick={clearFilters}>Clear filters</Button> : <Button variant="primary" onClick={() => void candidatesQ.refetch()}>Browse all candidates</Button>}
        </div>
      ) : (
        <>
          <div className={`candgrid${view === 'list' ? ' listview' : ''}`}>
            {items.map((c) => {
              const inCart = inCartIds.has(String(c.id))
              return (
                <div key={c.id}>
                  <CandidateCard
                    c={c}
                    inCart={inCart}
                    onAddToCart={inCart ? undefined : (id) => addMut.mutate(id)}
                  />
                </div>
              )
            })}
          </div>

          <nav aria-label="Pagination" className="row" style={{ justifyContent: 'center' }}>
            <button className="btn sec sm" disabled={page <= 1} onClick={() => setParam('page', String(page - 1))}>Previous</button>
            {Array.from({ length: totalPages }, (_, i) => i + 1).slice(0, 5).map((p) => (
              <button
                key={p}
                className={p === page ? 'btn pri sm' : 'btn sec sm'}
                onClick={() => setParam('page', String(p))}
              >
                {p}
              </button>
            ))}
            <button className="btn sec sm" disabled={page >= totalPages} onClick={() => setParam('page', String(page + 1))}>Next</button>
          </nav>
        </>
          )}
        </section>
      </div>
    </div>
  )
}
