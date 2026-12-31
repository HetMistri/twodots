import { useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'
import { MoneyText } from '../../components/ui/MoneyText'
import {
  catalogApi,
  ConfirmActions,
  errorMessage,
  FieldError,
  firstFieldError,
  formatDateTime,
  formatDateOnly,
  LockedBlock,
  Modal,
  pageResults,
  PageHead,
  pricingApi,
  rupeesToPaise,
  ToastView,
  useToast,
} from './shared'
import type { Price } from './shared'

function todayLocalInput(): string {
  const now = new Date()
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}T${pad(now.getHours())}:${pad(now.getMinutes())}`
}

export default function Prices() {
  const auth = useAuth()
  const qc = useQueryClient()
  const { toast, show, showError } = useToast()
  const canManage = auth.can('manage_profile_prices')

  const [scopeFilter, setScopeFilter] = useState('')
  const [page, setPage] = useState(1)

  const [scopeType, setScopeType] = useState<'category' | 'subcategory'>('category')
  const [categoryId, setCategoryId] = useState('')
  const [subcategoryId, setSubcategoryId] = useState('')
  const [priceRupees, setPriceRupees] = useState('')
  const [effectiveFrom, setEffectiveFrom] = useState(todayLocalInput())
  const [localError, setLocalError] = useState<string | null>(null)
  const [retireTarget, setRetireTarget] = useState<Price | null>(null)

  const listQ = useQuery({
    queryKey: ['pricing', 'profile-prices', scopeFilter, page],
    queryFn: () => pricingApi.list({ scope_type: scopeFilter || undefined, page }),
    enabled: canManage,
  })
  const catsQ = useQuery({
    queryKey: ['catalog', 'categories', 'true'],
    queryFn: () => catalogApi.categories({ is_active: 'true' }),
    enabled: canManage,
  })
  const subsQ = useQuery({
    queryKey: ['catalog', 'subcategories', 'true'],
    queryFn: () => catalogApi.subcategories({ is_active: 'true' }),
    enabled: canManage,
  })

  const prices = useMemo(() => pageResults<Price>(listQ.data), [listQ.data])
  const categories = useMemo(() => pageResults<{ id: number; name: string }>(catsQ.data), [catsQ.data])
  const subcategories = useMemo(() => pageResults<{ id: number; name: string; category: number }>(subsQ.data), [subsQ.data])

  const invalidate = () => void qc.invalidateQueries({ queryKey: ['pricing', 'profile-prices'] })

  const createMut = useMutation({
    mutationFn: (body: {
      scope_type: 'category' | 'subcategory'
      category?: number | null
      subcategory?: number | null
      price_paise: number
      effective_from: string
    }) => pricingApi.create(body),
    onSuccess: (data) => {
      show(`Price version ${data.version} created. Existing orders keep their snapshot.`)
      setPriceRupees('')
      invalidate()
    },
    onError: (err) => showError(err),
  })

  const retireMut = useMutation({
    mutationFn: (id: number) => pricingApi.retire(id),
    onSuccess: () => {
      show('Price version retired.')
      setRetireTarget(null)
      invalidate()
    },
    onError: (err) => showError(err),
  })

  const onCreate = (e: FormEvent) => {
    e.preventDefault()
    setLocalError(null)
    const paise = rupeesToPaise(priceRupees)
    if (paise === null || paise < 1) {
      setLocalError('Enter a price in rupees greater than zero (up to 2 decimal places, e.g. 499.50).')
      return
    }
    if (scopeType === 'category' && !categoryId) {
      setLocalError('Select a category for this price.')
      return
    }
    if (scopeType === 'subcategory' && !subcategoryId) {
      setLocalError('Select a subcategory for this price.')
      return
    }
    const when = new Date(effectiveFrom)
    if (!effectiveFrom || Number.isNaN(when.getTime())) {
      setLocalError('Choose a valid effective-from date and time.')
      return
    }
    createMut.mutate({
      scope_type: scopeType,
      category: scopeType === 'category' ? Number.parseInt(categoryId, 10) : null,
      subcategory: scopeType === 'subcategory' ? Number.parseInt(subcategoryId, 10) : null,
      price_paise: paise,
      effective_from: when.toISOString(),
    })
  }

  const totalPages = Math.max(1, Math.ceil((listQ.data?.count ?? 0) / 20))
  const disabledTitle = !canManage ? 'Requires manage_profile_prices permission' : undefined

  if (!canManage) {
    return (
      <div className="page">
        <PageHead title="Profile prices" sub="Versioned prices by category or subcategory." />
        <ToastView toast={toast} />
        <LockedBlock perm="manage_profile_prices" />
      </div>
    )
  }

  return (
    <div className="page">
      <PageHead title="Profile prices" sub="Versioned prices by category or subcategory. Retiring a version never changes existing orders." />
      <ToastView toast={toast} />

      {!canManage ? (
        <div style={{ marginBottom: 16 }}>
          <LockedBlock perm="manage_profile_prices" />
        </div>
      ) : null}

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="row" style={{ alignItems: 'end' }}>
          <div className="field" style={{ minWidth: 220, marginBottom: 0 }}>
            <Label htmlFor="price-scope-filter">Filter by scope</Label>
            <select
              id="price-scope-filter"
              className="inp"
              value={scopeFilter}
              onChange={(e) => { setScopeFilter(e.target.value); setPage(1) }}
            >
              <option value="">All scopes</option>
              <option value="category">Category</option>
              <option value="subcategory">Subcategory</option>
            </select>
          </div>
          <p className="small mut">
            {listQ.data ? `${listQ.data.count} price version(s). List is visible to staff; creation and retiring require manage_profile_prices.` : ''}
          </p>
        </div>
      </div>

      <div className="grid g23" style={{ alignItems: 'start' }}>
        <div>
          {listQ.isLoading ? (
            <LoadingState />
          ) : listQ.isError ? (
            <ErrorState message={errorMessage(listQ.error)} />
          ) : prices.length === 0 ? (
            <EmptyState />
          ) : (
            <>
              <div className="tblwrap">
                <table>
                  <caption>Profile price versions</caption>
                  <thead>
                    <tr>
                      <th>Scope</th>
                      <th>Category</th>
                      <th>Subcategory</th>
                      <th className="r">Price</th>
                      <th>Currency</th>
                      <th>Effective from</th>
                      <th>Version</th>
                      <th>Status</th>
                      <th>Changed by</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {prices.map((p) => (
                      <tr key={p.id}>
                        <td style={{ textTransform: 'capitalize' }}>{p.scope_type}</td>
                        <td>{p.category_name || '—'}</td>
                        <td>{p.subcategory_name || '—'}</td>
                        <td className="r"><MoneyText paise={p.price_paise} /></td>
                        <td>{p.currency}</td>
                        <td>{formatDateOnly(p.effective_from)}</td>
                        <td className="num">v{p.version}</td>
                        <td>
                          <span className={p.is_active ? 'badge b-ok' : 'badge b-neu'}>{p.is_active ? 'Active' : 'Retired'}</span>
                        </td>
                        <td className="small">{p.changed_by ?? '—'}<span className="mut" style={{ display: 'block' }}>{formatDateTime(p.updated_at)}</span></td>
                        <td>
                          {p.is_active ? (
                            <Button variant="danger" className="sm" disabled={!canManage} title={disabledTitle} onClick={() => setRetireTarget(p)}>Retire</Button>
                          ) : (
                            <span className="small mut">—</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="spread" style={{ marginTop: 12 }}>
                <p className="small mut">Page {page} of {totalPages}</p>
                <div className="row">
                  <Button variant="secondary" disabled={page <= 1 || listQ.isFetching} onClick={() => setPage((p) => Math.max(1, p - 1))}>Previous</Button>
                  <Button variant="secondary" disabled={page >= totalPages || listQ.isFetching} onClick={() => setPage((p) => p + 1)}>Next</Button>
                </div>
              </div>
            </>
          )}
        </div>

        <div className="card">
          <h3>Create price version</h3>
          <form onSubmit={onCreate} noValidate style={{ marginTop: 12 }}>
            <fieldset disabled={!canManage} style={{ border: 0, padding: 0, margin: 0 }}>
              <div className="field">
                <Label>Scope</Label>
                <div className="row" style={{ gap: 18 }}>
                  <label className="chk">
                    <input id="price-scope-category" name="price-scope" type="radio" checked={scopeType === 'category'} onChange={() => setScopeType('category')} />
                    <span>Category</span>
                  </label>
                  <label className="chk">
                    <input id="price-scope-subcategory" name="price-scope" type="radio" checked={scopeType === 'subcategory'} onChange={() => setScopeType('subcategory')} />
                    <span>Subcategory</span>
                  </label>
                </div>
              </div>
              {scopeType === 'category' ? (
                <div className="field">
                  <Label htmlFor="price-category">Category *</Label>
                  <select id="price-category" className="inp" value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
                    <option value="">Select a category</option>
                    {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select>
                </div>
              ) : (
                <div className="field">
                  <Label htmlFor="price-subcategory">Subcategory *</Label>
                  <select id="price-subcategory" className="inp" value={subcategoryId} onChange={(e) => setSubcategoryId(e.target.value)}>
                    <option value="">Select a subcategory</option>
                    {subcategories.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
                  </select>
                </div>
              )}
              <div className="field">
                <Label htmlFor="price-rupees">Price (₹) *</Label>
                <Input id="price-rupees" inputMode="decimal" value={priceRupees} onChange={(e) => setPriceRupees(e.target.value)} placeholder="499.00" error={Boolean(firstFieldError(createMut.error, 'price_paise'))} />
                <p className="hint">Converted to integer paise (₹499.00 = 49900 paise). Must be greater than zero.</p>
                <FieldError text={firstFieldError(createMut.error, 'price_paise')} />
              </div>
              <div className="field">
                <Label htmlFor="price-effective">Effective from *</Label>
                <Input id="price-effective" type="datetime-local" value={effectiveFrom} onChange={(e) => setEffectiveFrom(e.target.value)} />
              </div>
            </fieldset>
            {localError ? <div className="alert a-err" role="alert" style={{ marginBottom: 12 }}><span>{localError}</span></div> : null}
            {createMut.isError ? <div className="alert a-err" role="alert" style={{ marginBottom: 12 }}><span>{errorMessage(createMut.error)}</span></div> : null}
            <Button type="submit" disabled={!canManage || createMut.isPending} title={disabledTitle} className="w">
              {createMut.isPending ? 'Creating…' : 'Create price version'}
            </Button>
            {!canManage ? <p className="hint small" style={{ marginTop: 8 }}>Requires <span className="pcode">manage_profile_prices</span> to create or retire prices.</p> : null}
          </form>
        </div>
      </div>

      <Modal title="Retire this price version?" open={retireTarget !== null} onClose={() => setRetireTarget(null)}>
        <p className="small">
          Retire <b>{retireTarget?.scope_type}</b> price{' '}
          {retireTarget ? <MoneyText paise={retireTarget.price_paise} /> : null} (version {retireTarget?.version})?
          Existing orders keep snapshot. The version cannot be reactivated — create a new version instead.
        </p>
        <ConfirmActions
          onCancel={() => setRetireTarget(null)}
          onConfirm={() => retireTarget && retireMut.mutate(retireTarget.id)}
          confirmLabel="Retire version"
          danger
          pending={retireMut.isPending}
        />
      </Modal>
    </div>
  )
}
