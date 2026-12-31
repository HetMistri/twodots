import { useDeferredValue, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Button } from '../../components/ui/Button'
import { EmptyState, ErrorState, LoadingState } from '../../components/ui/StateViews'
import type { Page } from './shared'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { errorMessage, LockedBlock, PageHead } from './shared'
import { useAuth } from '../../lib/auth/AuthContext'

export interface CommerceColumn<T> {
  label: string
  align?: 'left' | 'right'
  render: (record: T) => ReactNode
}

export interface CommerceTableProps<T> {
  title: string
  description: string
  permission: string
  searchLabel: string
  searchPlaceholder: string
  columns: CommerceColumn<T>[]
  queryKey: string
  initialSearch?: string
  fetchPage: (params: { page: number; page_size: number; search?: string }) => Promise<Page<T>>
}

const PAGE_SIZE = 20

export function CommerceTable<T>({
  title,
  description,
  permission,
  searchLabel,
  searchPlaceholder,
  columns,
  queryKey,
  initialSearch = '',
  fetchPage,
}: CommerceTableProps<T>) {
  const auth = useAuth()
  const canView = auth.can(permission)
  const [page, setPage] = useState(1)
  const [searchInput, setSearchInput] = useState(initialSearch)
  const search = useDeferredValue(searchInput.trim())
  const query = useQuery({
    queryKey: ['admin-commerce', queryKey, page, search],
    queryFn: () => fetchPage({ page, page_size: PAGE_SIZE, search: search || undefined }),
    enabled: canView,
  })
  const totalPages = query.data ? Math.max(1, Math.ceil(query.data.count / PAGE_SIZE)) : 1

  return (
    <div className="page">
      <PageHead title={title} sub={description} />
      {!canView ? (
        <LockedBlock perm={permission} />
      ) : (
        <>
          <div className="card" style={{ marginBottom: 16 }}>
            <Label htmlFor={`${queryKey}-search`}>{searchLabel}</Label>
            <Input
              id={`${queryKey}-search`}
              name={`${queryKey}-search`}
              type="search"
              value={searchInput}
              placeholder={searchPlaceholder}
              onChange={(event) => {
                setSearchInput(event.target.value)
                setPage(1)
              }}
            />
          </div>
          {query.isLoading ? (
            <div aria-busy="true"><LoadingState /></div>
          ) : query.isError || !query.data ? (
            <>
              <ErrorState message={errorMessage(query.error)} />
              <Button onClick={() => void query.refetch()}>Retry</Button>
            </>
          ) : query.data.results.length === 0 ? (
            <>
              <EmptyState title={`No ${title.toLowerCase()} found`} message="Try another search or clear the current filter." />
              {searchInput ? <Button variant="secondary" onClick={() => { setSearchInput(''); setPage(1) }}>Clear filters</Button> : null}
            </>
          ) : (
            <>
              <div className="tblwrap">
                <table>
                  <caption>{title} — {query.data.count} records</caption>
                  <thead>
                    <tr>{columns.map((column) => <th key={column.label} scope="col" className={column.align === 'right' ? 'r' : undefined}>{column.label}</th>)}</tr>
                  </thead>
                  <tbody>
                    {query.data.results.map((record, index) => (
                      <tr key={(record as { id?: number }).id ?? index}>
                        {columns.map((column) => <td key={column.label} className={column.align === 'right' ? 'r' : undefined}>{column.render(record)}</td>)}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <nav aria-label={`${title} pagination`} className="row" style={{ marginTop: 14 }}>
                <Button variant="secondary" disabled={page <= 1} onClick={() => setPage((value) => Math.max(1, value - 1))}>Previous</Button>
                <span>Page {page} of {totalPages} ({query.data.count} total)</span>
                <Button variant="secondary" disabled={page >= totalPages} onClick={() => setPage((value) => value + 1)}>Next</Button>
              </nav>
            </>
          )}
        </>
      )}
    </div>
  )
}

export function StatusBadge({ value }: { value: string | null | undefined }) {
  const status = value || 'Not recorded'
  const normalized = status.toLowerCase()
  const tone = ['paid', 'confirmed', 'captured', 'active', 'succeeded'].includes(normalized)
    ? 'b-ok'
    : ['pending_payment', 'created', 'authorized', 'pending'].includes(normalized)
      ? 'b-warn'
      : ['failed', 'cancelled', 'refunded'].includes(normalized)
        ? 'b-err'
        : 'b-neu'
  return <span className={`badge ${tone}`}>{status.replaceAll('_', ' ')}</span>
}
