import { useMemo } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { discoveryApi } from '../../features/discovery/api'
import { apiClient } from '../../lib/api/client'
import { Button } from '../../components/ui/Button'
import { MoneyText } from '../../components/ui/MoneyText'
import { ErrorState, LoadingState } from '../../components/ui/StateViews'
import {
  ToastView,
  errorInfo,
  initials,
  normalizePage,
  useLocalToast,
  type BackendCart,
  type BackendPreview,
  type BackendPurchase,
} from './shared'

export default function CandidatePreview() {
  const { id } = useParams()
  const numId = Number(id)
  const qc = useQueryClient()
  const { toast, show, showError } = useLocalToast()

  const previewQ = useQuery({
    queryKey: ['discovery', 'preview', numId],
    queryFn: async () => (await discoveryApi.preview(numId!)) as unknown as BackendPreview,
    enabled: !!numId,
    retry: false,
  })

  const purchasesQ = useQuery({
    queryKey: ['payments', 'purchases', 'check', numId],
    queryFn: async () =>
      normalizePage<BackendPurchase>(
        await apiClient.get<unknown>('/v1/payments/purchases?page=1&page_size=50'),
      ).results,
    enabled: !!numId,
  })
  const purchased = useMemo(
    () => (purchasesQ.data ?? []).some((p) => String(p.employee_id) === String(numId)),
    [purchasesQ.data, id],
  )

  const cartQ = useQuery({
    queryKey: ['discovery', 'cart'],
    queryFn: async () => (await discoveryApi.cart()) as unknown as BackendCart,
  })
  const inCart = useMemo(
    () => (cartQ.data?.items ?? []).some((i) => String(i.employee?.id) === String(numId)),
    [cartQ.data, id],
  )

  const addMut = useMutation({
    mutationFn: () => discoveryApi.addToCart(numId),
    onSuccess: () => {
      show('Added to cart')
      void qc.invalidateQueries({ queryKey: ['discovery', 'cart'] })
    },
    onError: (err) => showError(err, 'Could not add this candidate to the cart.'),
  })

  if (previewQ.isLoading) return <div className="page" aria-busy="true"><LoadingState /></div>

  if (previewQ.isError) {
    const info = errorInfo(previewQ.error)
    if (info.status === 404) {
      return (
        <div className="page">
          <div className="empty">
            <span className="eic" aria-hidden="true">∅</span>
            <h1>Candidate not available</h1>
            <p>This candidate is not available for discovery.</p>
            <Link className="btn pri" to="/employer/search">Back to search</Link>
          </div>
        </div>
      )
    }
    return (
      <div className="page">
        <ErrorState message="This candidate preview could not be loaded." />
        <Button onClick={() => void previewQ.refetch()}>Retry</Button>
      </div>
    )
  }

  const c = previewQ.data
  if (!c) return <div className="page"><ErrorState message="Candidate not found." /></div>

  return (
    <div className="page">
      <ToastView toast={toast} />
      <Link to="/employer/search">← Back to search</Link>

      {purchased && (
        <div className="alert a-ok" role="status">
          You have purchased this profile.
        </div>
      )}

      <article className="cand card">
        <div className="avatar" aria-hidden="true">{initials(c.anonymous_label)}</div>
        <h1>{c.anonymous_label}</h1>
        {c.headline && <p>{c.headline}</p>}
        {c.category && <span className="chip">{c.category}</span>}
        <p className="small mut">
          {[c.city, c.experience_months != null ? `${c.experience_months} months experience` : null]
            .filter(Boolean)
            .join(' · ')}
        </p>
        {(c.skills?.length ?? 0) > 0 && (
          <p className="small">
            {(c.skills ?? []).map((s) => (
              <span key={s} className="chip">{s}</span>
            ))}
          </p>
        )}
        <p className="price">
          {c.price_paise != null ? <MoneyText paise={c.price_paise} /> : 'Price unavailable'}
        </p>
        <p className="small mut">🔒 Contact details and CV unlock after purchase</p>

        <div className="row">
          {purchased ? (
            <Link className="btn pri" to={`/employer/candidates/${numId}`}>View unlocked profile</Link>
          ) : inCart ? (
            <>
              <Button disabled aria-disabled="true">In cart</Button>
              <Link className="btn sec" to="/employer/cart">View cart</Link>
            </>
          ) : (
            <Button onClick={() => addMut.mutate()} disabled={addMut.isPending}>
              {addMut.isPending ? 'Adding…' : 'Add to cart'}
            </Button>
          )}
          <Link className="btn sec" to={`/employer/candidates/${numId}`}>View full profile</Link>
        </div>
      </article>
    </div>
  )
}
