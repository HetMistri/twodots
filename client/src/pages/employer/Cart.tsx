import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { discoveryApi } from '../../features/discovery/api'
import { CartLineItem } from '../../components/domain/CartLineItem'
import { Button } from '../../components/ui/Button'
import { MoneyText } from '../../components/ui/MoneyText'
import { ErrorState, LoadingState } from '../../components/ui/StateViews'
import {
  ToastView,
  formatDateTime,
  useLocalToast,
  type BackendCart,
} from './shared'

export default function Cart() {
  const qc = useQueryClient()
  const { toast, show, showError } = useLocalToast()

  const cartQ = useQuery({
    queryKey: ['discovery', 'cart'],
    queryFn: async () => (await discoveryApi.cart()) as unknown as BackendCart,
  })

  const removeMut = useMutation({
    mutationFn: (pk: string | number) => discoveryApi.removeFromCart(Number(pk)),
    onSuccess: () => {
      show('Removed from cart')
      void qc.invalidateQueries({ queryKey: ['discovery', 'cart'] })
    },
    onError: (err) => showError(err, 'Could not remove this item from the cart.'),
  })

  if (cartQ.isLoading) return <div className="page" aria-busy="true"><LoadingState /></div>
  if (cartQ.isError || !cartQ.data) {
    return (
      <div className="page">
        <h1>Cart</h1>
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
      <h1>Cart</h1>

      {empty ? (
        <div className="empty">
          <span className="eic" aria-hidden="true">∅</span>
          <p>Your cart is empty.</p>
          <Link className="btn pri" to="/employer/search">Search candidates</Link>
        </div>
      ) : (
        <ul>
          {items.map((item) => (
            <li key={item.id}>
              <CartLineItem
                item={{
                  id: String(item.id),
                  employee_id: String(item.employee?.id ?? ''),
                  anonymous_label: item.employee?.anonymous_label,
                  unit_price_paise: item.unit_price_paise,
                  version: item.price_version ?? 0,
                }}
                onRemove={(pk) => removeMut.mutate(pk)}
              />
              <p className="small mut">
                {item.employee?.category ? `${item.employee.category} · ` : ''}
                Added {formatDateTime(item.added_at)}
              </p>
            </li>
          ))}
        </ul>
      )}

      <div className="card">
        <p>
          Total: <MoneyText paise={cart.total_paise} /> {cart.currency || 'INR'}
        </p>
        <p className="small mut">{items.length} item{items.length === 1 ? '' : 's'} in cart</p>
        <div className="row">
          {empty ? (
            <button type="button" className="btn pri" disabled>Checkout</button>
          ) : (
            <Link className="btn pri" to="/employer/checkout">Checkout</Link>
          )}
          <Link className="btn sec" to="/employer/search">Continue browsing</Link>
        </div>
      </div>
    </div>
  )
}
