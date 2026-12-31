import { useMemo } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { Lock } from 'lucide-react'
import { discoveryApi } from '../../features/discovery/api'
import { apiClient } from '../../lib/api/client'
import { Button } from '../../components/ui/Button'
import { MoneyText } from '../../components/ui/MoneyText'
import { ErrorState, LoadingState } from '../../components/ui/StateViews'
import {
  ToastView,
  errorInfo,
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
    [purchasesQ.data, numId],
  )

  const cartQ = useQuery({
    queryKey: ['discovery', 'cart'],
    queryFn: async () => (await discoveryApi.cart()) as unknown as BackendCart,
  })
  const inCart = useMemo(
    () => (cartQ.data?.items ?? []).some((i) => String(i.employee?.id) === String(numId)),
    [cartQ.data, numId],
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
      <div className="pagehead">
        <div><h1>{c.anonymous_label}</h1></div>
        <div className="acts">
          <Link className="btn sec" to="/employer/search">← Back to results</Link>
          {purchased ? <Link className="btn pri" to={`/employer/candidates/${numId}`}>View purchased profile</Link> : inCart ? <Link className="btn pri" to="/employer/cart">View cart</Link> : <Button onClick={() => addMut.mutate()} disabled={addMut.isPending || c.price_paise == null}>{addMut.isPending ? 'Adding…' : c.price_paise == null ? 'Price unavailable' : <>Add to cart · <MoneyText paise={c.price_paise} /></>}</Button>}
        </div>
      </div>

      {purchased && (
        <div className="alert a-ok" role="status">
          You have purchased this profile.
        </div>
      )}

      <div className="grid g32">
        <div className="stack">
          <section className="card" aria-labelledby="preview-headline">
            <h2 id="preview-headline">Headline</h2>
            <p style={{ marginTop: 8 }}>{c.headline || 'No headline provided.'}</p>
            <div className="div" />
            <h3 style={{ marginBottom: 10 }}>Skills</h3>
            {(c.skills?.length ?? 0) > 0 ? <div className="row">{c.skills?.map((skill) => <span key={skill} className="chip">{skill}</span>)}</div> : <p className="small mut">No skills listed.</p>}
          </section>
          <section className="card" aria-labelledby="preview-contact">
            <h2 id="preview-contact">Contact &amp; CV</h2>
            <div className="lockbox" style={{ marginTop: 12 }}>
              <Lock className="ic lg" aria-hidden="true" />
              <p style={{ marginTop: 8 }}>Contact details and CV are available after purchase.</p>
              {purchased ? <Link className="btn pri sm" style={{ marginTop: 12 }} to={`/employer/candidates/${numId}`}>Open purchased profile</Link> : inCart ? <Link className="btn pri sm" style={{ marginTop: 12 }} to="/employer/cart">Continue to cart</Link> : <Button variant="primary" size="sm" style={{ marginTop: 12 }} onClick={() => addMut.mutate()} disabled={addMut.isPending || c.price_paise == null}>{addMut.isPending ? 'Adding…' : 'Add to cart to continue'}</Button>}
            </div>
          </section>
        </div>
        <aside className="stack" aria-label="Candidate summary">
          <section className="card" aria-labelledby="preview-glance">
            <h2 id="preview-glance">At a glance</h2>
            <dl className="kv" style={{ marginTop: 12, gridTemplateColumns: '120px 1fr' }}>
              <dt>Experience</dt><dd>{c.experience_months != null ? `${c.experience_months} months` : 'Not provided'}</dd>
              <dt>Location</dt><dd>{c.city || 'Not provided'}</dd>
              <dt>Category</dt><dd>{c.category || 'Not provided'}</dd>
            </dl>
            <div className="div" />
            <p className="price money">{c.price_paise != null ? <MoneyText paise={c.price_paise} /> : 'Price unavailable'} <small>INR · confirmed at checkout</small></p>
          </section>
        </aside>
      </div>
    </div>
  )
}
