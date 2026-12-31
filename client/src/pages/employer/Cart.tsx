import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { AlertTriangle, Lock, ShoppingCart, X } from 'lucide-react'
import { discoveryApi } from '../../features/discovery/api'
import { Button } from '../../components/ui/Button'
import { MoneyText } from '../../components/ui/MoneyText'
import { ErrorState, LoadingState } from '../../components/ui/StateViews'
import { ToastView, useLocalToast, type BackendCart } from './shared'

export default function Cart() {
  const qc = useQueryClient()
  const { toast, show, showError } = useLocalToast()
  const cartQ = useQuery({
    queryKey: ['discovery', 'cart'],
    queryFn: async () => (await discoveryApi.cart()) as unknown as BackendCart,
  })
  const removeMut = useMutation({
    mutationFn: (pk: number) => discoveryApi.removeFromCart(pk),
    onSuccess: () => {
      show('Removed from cart')
      void qc.invalidateQueries({ queryKey: ['discovery', 'cart'] })
    },
    onError: (err) => showError(err, 'Could not remove this item from the cart.'),
  })

  if (cartQ.isLoading) return <div className="page" aria-busy="true"><div className="pagehead"><div><h1>Your cart</h1></div></div><LoadingState label="Loading your cart…" /></div>
  if (cartQ.isError || !cartQ.data) {
    return (
      <div className="page">
        <div className="pagehead"><div><h1>Your cart</h1></div></div>
        <ErrorState message="Your cart could not be loaded." />
        <Button onClick={() => void cartQ.refetch()}>Retry</Button>
      </div>
    )
  }

  const cart = cartQ.data
  const items = cart.items ?? []
  const empty = items.length === 0

  return (
    <div className="page">
      <ToastView toast={toast} />
      <div className="pagehead"><div><h1>Your cart</h1></div></div>

      {empty ? (
        <div className="empty">
          <span className="eic"><ShoppingCart className="ic lg" aria-hidden="true" /></span>
          <h2>Your cart is empty</h2>
          <p className="small mut" style={{ margin: '8px 0 16px' }}>Total: <MoneyText paise={cart.total_paise} /> {cart.currency || 'INR'}</p>
          <Link className="btn pri" to="/employer/search">Find candidates</Link>
        </div>
      ) : (
        <div className="grid g32">
          <div className="tblwrap" tabIndex={0} aria-label="Cart items">
            <table style={{ minWidth: 560 }}>
              <thead><tr><th>Candidate</th><th>Category</th><th>Price version</th><th className="r">Unit price (INR)</th><th className="r">Remove</th></tr></thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <Link to={`/employer/candidates/${item.employee?.id}/preview`}>
                        {item.employee?.anonymous_label || `Candidate #${item.employee?.id}`}
                      </Link>
                      {item.employee?.city && <p className="cap">{item.employee.city}</p>}
                    </td>
                    <td>{item.employee?.category || '—'}</td>
                    <td className="num">v{item.price_version ?? '—'}</td>
                    <td className="r num"><MoneyText paise={item.unit_price_paise} /></td>
                    <td className="r">
                      <Button variant="ghost" size="sm" onClick={() => removeMut.mutate(item.id)} disabled={removeMut.isPending} aria-label={`Remove ${item.employee?.anonymous_label || 'candidate'} from cart`}>
                        <X className="ic sm" aria-hidden="true" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="tbl-cap">
              <span>Prices are checked again at checkout.</span>
              <span>Already purchased profiles cannot be purchased again.</span>
            </div>
          </div>
          <div className="stack">
            <div className="card">
              <h3>Order summary</h3>
              <div className="stack small" style={{ gap: 9, marginTop: 14 }}>
                {items.map((item) => (
                  <div className="spread" key={item.id}>
                    <span className="mut">{item.employee?.anonymous_label || `Candidate #${item.employee?.id}`}</span>
                    <b className="num"><MoneyText paise={item.unit_price_paise} /></b>
                  </div>
                ))}
                <div className="div" style={{ margin: '4px 0' }} />
                <div className="spread"><b style={{ color: 'var(--ink-900)' }}>Total payable</b><span className="price" style={{ fontSize: 22 }}><MoneyText paise={cart.total_paise} /></span></div>
                <p className="cap">Server total, charged in {cart.currency || 'INR'} through Razorpay.</p>
              </div>
            </div>
            <Link className="btn pri w" to="/employer/checkout"><Lock className="ic sm" aria-hidden="true" /> Pay securely with Razorpay</Link>
            <p className="cap" style={{ textAlign: 'center' }}>Access opens after payment is confirmed.</p>
            <div className="alert a-warn"><AlertTriangle className="ic" aria-hidden="true" /><p className="small"><b>If a price changed since you added a profile,</b> you’ll see the updated total before payment.</p></div>
            <Link className="btn sec w" to="/employer/search">Continue browsing</Link>
          </div>
        </div>
      )}
    </div>
  )
}
