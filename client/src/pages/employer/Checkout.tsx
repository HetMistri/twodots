import { useEffect, useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { discoveryApi } from '../../features/discovery/api'
import { paymentsApi } from '../../features/payments/api'
import { apiClient } from '../../lib/api/client'
import { formatPaise } from '../../lib/money'
import { Button } from '../../components/ui/Button'
import { MoneyText } from '../../components/ui/MoneyText'
import { ErrorState, LoadingState } from '../../components/ui/StateViews'
import { VerifyingPayment } from '../../components/ui/VerifyingPayment'
import {
  ToastView,
  errorInfo,
  useLocalToast,
  type BackendCart,
  type BackendOrderDetail,
} from './shared'

/* Minimal Razorpay checkout.js typings (this page only). Access is granted
 * ONLY after the backend verifies the signature — the client-side Razorpay
 * success handler never unlocks anything by itself. */
interface RazorpaySuccessResponse {
  razorpay_order_id: string
  razorpay_payment_id: string
  razorpay_signature: string
}
interface RazorpayOptions {
  key: string
  amount: number
  currency: string
  order_id: string
  name: string
  description?: string
  theme?: { color: string }
  handler: (response: RazorpaySuccessResponse) => void
  modal?: { ondismiss?: () => void }
}
interface RazorpayInstance {
  open: () => void
  on?: (event: string, cb: (response: unknown) => void) => void
}
type RazorpayConstructor = new (opts: RazorpayOptions) => RazorpayInstance

declare global {
  interface Window {
    Razorpay?: RazorpayConstructor
  }
}

type Phase =
  | 'idle'
  | 'creating-order'
  | 'sdk-loading'
  | 'sdk-open'
  | 'verifying'
  | 'success'
  | 'failed'
  | 'price-changed'
  | 'config-error'

interface ConflictAlert {
  code: string
  message: string
  linkTo: string
  linkLabel: string
}

function newKey(): string {
  return crypto.randomUUID().slice(0, 40)
}

function loadRazorpaySdk(): Promise<boolean> {
  return new Promise((resolve) => {
    if (window.Razorpay) return resolve(true)
    const existing = document.getElementById('razorpay-sdk') as HTMLScriptElement | null
    if (existing) {
      existing.addEventListener('load', () => resolve(!!window.Razorpay))
      existing.addEventListener('error', () => resolve(false))
      return
    }
    const script = document.createElement('script')
    script.id = 'razorpay-sdk'
    script.src = 'https://checkout.razorpay.com/v1/checkout.js'
    script.async = true
    script.onload = () => resolve(!!window.Razorpay)
    script.onerror = () => resolve(false)
    document.body.appendChild(script)
  })
}

export default function Checkout() {
  const qc = useQueryClient()
  const { toast, show, showError } = useLocalToast()
  const razorpayKey = (import.meta.env.VITE_RAZORPAY_KEY_ID as string | undefined) ?? ''

  const cartQ = useQuery({
    queryKey: ['discovery', 'cart'],
    queryFn: async () => (await discoveryApi.cart()) as unknown as BackendCart,
  })
  const cart = cartQ.data

  const [phase, setPhase] = useState<Phase>('idle')
  const [conflict, setConflict] = useState<ConflictAlert | null>(null)
  const [priceToken, setPriceToken] = useState<string>('')
  const [genericError, setGenericError] = useState<string>('')
  const [paidOrder, setPaidOrder] = useState<BackendOrderDetail | null>(null)
  const [verifyResponse, setVerifyResponse] = useState<RazorpaySuccessResponse | null>(null)
  const [verifyError, setVerifyError] = useState<string>('')
  const idempotencyRef = useRef<string>(newKey())
  const phaseRef = useRef<Phase>('idle')
  phaseRef.current = phase

  // Focus mode: hide shell chrome while paying (restored on unmount).
  useEffect(() => {
    document.body.classList.add('focusmode')
    return () => document.body.classList.remove('focusmode')
  }, [])

  const busy =
    phase === 'creating-order' || phase === 'sdk-loading' || phase === 'sdk-open' || phase === 'verifying'

  const verifyPayment = async (resp: RazorpaySuccessResponse, order: BackendOrderDetail) => {
    setPhase('verifying')
    setVerifyError('')
    try {
      await paymentsApi.verify({
        razorpay_order_id: resp.razorpay_order_id,
        razorpay_payment_id: resp.razorpay_payment_id,
        razorpay_signature: resp.razorpay_signature,
      })
      setPaidOrder(order)
      setVerifyResponse(null)
      setPhase('success')
      void qc.invalidateQueries({ queryKey: ['discovery', 'cart'] })
      void qc.invalidateQueries({ queryKey: ['payments'] })
      void qc.invalidateQueries({ queryKey: ['purchases'] })
      void qc.invalidateQueries({ queryKey: ['orders'] })
    } catch (err) {
      setVerifyResponse(resp)
      setPaidOrder(order)
      setVerifyError(
        'We could not verify this payment with the server yet. Access is not unlocked until verification succeeds.',
      )
      void err
      setPhase('failed')
    }
  }

  const startCheckout = async (key: string) => {
    if (!cart || (cart.items?.length ?? 0) === 0) return
    setConflict(null)
    setGenericError('')
    setVerifyError('')
    setPhase('creating-order')
    let order: BackendOrderDetail
    try {
      order = await apiClient.post<BackendOrderDetail>('/v1/employees/me/orders/checkout', {
        idempotency_key: key,
      })
    } catch (err) {
      const info = errorInfo(err)
      if (info.status === 409 && info.code === 'price_changed') {
        setPriceToken(info.fields.confirmation_token ?? '')
        setPhase('price-changed')
        return
      }
      if (info.status === 409 && info.code === 'cart_empty') {
        setConflict({
          code: info.code,
          message: info.message || 'Your cart is empty.',
          linkTo: '/employer/cart',
          linkLabel: 'View cart',
        })
      } else if (info.status === 409 && info.code === 'already_purchased') {
        setConflict({
          code: info.code,
          message: info.message || 'One or more profiles in your cart have already been purchased.',
          linkTo: '/employer/purchases',
          linkLabel: 'View purchases',
        })
      } else if (info.status === 409 && info.code === 'price_unavailable') {
        setConflict({
          code: info.code,
          message: info.message || 'The current price is unavailable for one or more items.',
          linkTo: '/employer/cart',
          linkLabel: 'Return to cart',
        })
      } else {
        setGenericError(info.message || 'Checkout could not be started. Your cart is unchanged.')
      }
      setPhase('idle')
      return
    }

    // Payments must be configured with a publishable key before the SDK can
    // open. Never fake success when it is missing.
    if (!razorpayKey) {
      setPhase('config-error')
      return
    }
    if (!order.razorpay_order_id) {
      setGenericError('The payment order could not be created. Your cart is unchanged.')
      setPhase('idle')
      return
    }

    setPhase('sdk-loading')
    const loaded = await loadRazorpaySdk()
    if (!loaded || !window.Razorpay) {
      setGenericError('The payment window could not be loaded. Your cart is unchanged — please retry.')
      setPhase('idle')
      return
    }

    setPhase('sdk-open')
    const instance = new window.Razorpay({
      key: razorpayKey,
      order_id: order.razorpay_order_id,
      amount: order.total_paise,
      currency: order.currency || 'INR',
      name: 'Twodots',
      description: 'Profile access purchase',
      theme: { color: '#0077B6' },
      handler: (response) => {
        void verifyPayment(response, order)
      },
      modal: {
        ondismiss: () => {
          if (phaseRef.current !== 'success' && phaseRef.current !== 'verifying') {
            setPhase('idle')
          }
        },
      },
    })
    instance.on?.('payment.failed', () => {
      // A failed payment attempt consumes this idempotency key's attempt;
      // the next retry creates a fresh order.
      idempotencyRef.current = newKey()
      setVerifyResponse(null)
      setPhase('failed')
    })
    instance.open()
  }

  const confirmPriceChange = async () => {
    const cartId = cart?.id
    if (cartId == null || !priceToken) {
      showError(new Error('Price confirmation is unavailable for this cart.'), 'Price confirmation is unavailable. Please return to your cart.')
      setPhase('idle')
      return
    }
    try {
      const res = await apiClient.post<{ confirmed: boolean; message: string; confirmed_price_paise: number }>(
        `/v1/employees/checkout/confirm/${cartId}`,
        { token: priceToken },
      )
      show(`Prices confirmed at current prices. New total: ${formatPaise(res.confirmed_price_paise)}`)
      setPriceToken('')
      await qc.invalidateQueries({ queryKey: ['discovery', 'cart'] })
      await cartQ.refetch()
      // New attempt at the confirmed prices: fresh idempotency key, one retry.
      idempotencyRef.current = newKey()
      setPhase('idle')
      void startCheckout(idempotencyRef.current)
    } catch (err) {
      showError(err, 'The price change could not be confirmed. Please review your cart.')
      setPhase('idle')
    }
  }

  const retryPayment = () => {
    idempotencyRef.current = newKey()
    setVerifyResponse(null)
    setPhase('idle')
    void startCheckout(idempotencyRef.current)
  }

  if (cartQ.isLoading) {
    return <div className="page" aria-busy="true"><h1>Checkout</h1><LoadingState /></div>
  }
  if (cartQ.isError || !cart) {
    return (
      <div className="page">
        <h1>Checkout</h1>
        <ErrorState message="Your order summary could not be loaded." />
        <Button onClick={() => void cartQ.refetch()}>Retry</Button>
      </div>
    )
  }

  const items = cart.items ?? []
  const empty = items.length === 0

  return (
    <div className="page">
      <ToastView toast={toast} />
      <div className="pagehead"><div><h1>Checkout</h1></div></div>

      <div className="grid g2">
      <div className="card">
        <h2>Order summary</h2>
        {empty ? (
          <p>Your cart is empty.</p>
        ) : (
          <ul>
            {items.map((item) => (
              <li key={item.id} className="row">
                <span>{item.employee?.anonymous_label ?? `Candidate ${item.employee?.id ?? ''}`}</span>
                <span className="small mut">{item.employee?.category ?? ''}</span>
                <MoneyText paise={item.unit_price_paise} />
              </li>
            ))}
          </ul>
        )}
        <p>
          Total: <MoneyText paise={cart.total_paise} /> {cart.currency || 'INR'}
        </p>
      </div>

      <div className="card">
        <h2>Payment</h2>
        <p className="small mut">
          Secure payment via Razorpay. Access unlocks only after the server verifies your payment.
        </p>

        {!razorpayKey && phase !== 'config-error' && (
          <p className="alert a-warn" role="status">
            Online payments are not configured yet. Your cart is unchanged.
          </p>
        )}

        {phase === 'creating-order' && <p role="status">Creating your payment order…</p>}
        {phase === 'sdk-loading' && <p role="status">Loading secure payment window…</p>}
        {phase === 'verifying' && <VerifyingPayment state="verifying" />}

        {genericError && (
          <p className="alert a-err" role="alert">{genericError}</p>
        )}

        {conflict && (
          <div className="alert a-err" role="alert">
            <p>{conflict.message}</p>
            <Link to={conflict.linkTo}>{conflict.linkLabel}</Link>
          </div>
        )}

        {phase === 'config-error' && (
          <div className="alert a-err" role="alert">
            <p>
              Online payments are not configured (missing publishable key). Your cart is unchanged.
            </p>
          </div>
        )}

        {phase === 'failed' && verifyResponse && (
          <div className="alert a-err" role="alert">
            <p>{verifyError || 'Payment verification failed.'}</p>
            <div className="row">
              <Button
                onClick={() => {
                  if (verifyResponse && paidOrder) void verifyPayment(verifyResponse, paidOrder)
                }}
              >
                Verify again
              </Button>
              <Button variant="secondary" onClick={retryPayment}>Retry payment</Button>
            </div>
          </div>
        )}

        {!busy && phase !== 'success' && (
          <div className="row">
            <Button onClick={() => void startCheckout(idempotencyRef.current)} disabled={empty}>
              <svg className="ic sm" aria-hidden="true"><use href="#i-lock" /></svg> Pay now
            </Button>
            <Link className="btn sec" to="/employer/cart">Back to cart</Link>
          </div>
        )}
        {empty && <p className="small mut">Add a candidate to your cart before checking out.</p>}
      </div>
      </div>

      {phase === 'price-changed' && (
        <div className="modal" role="dialog" aria-modal="true" aria-label="Price changed">
          <div className="box">
            <h2>Price changed</h2>
            <p>Prices changed since these items were added. Confirm to continue at current prices?</p>
            <div className="row">
              <Button onClick={() => void confirmPriceChange()}>Confirm new price</Button>
              <Button variant="secondary" onClick={() => { setPriceToken(''); setPhase('idle') }}>
                Cancel
              </Button>
            </div>
          </div>
        </div>
      )}

      {phase === 'failed' && !verifyResponse && (
        <div className="modal" role="dialog" aria-modal="true" aria-label="Payment failed">
          <div className="box">
            <h2>Payment failed</h2>
            <p>No amount was captured and no access was granted. Cart unchanged.</p>
            <div className="row">
              <Button onClick={retryPayment}>Retry payment</Button>
              <Button variant="secondary" onClick={() => setPhase('idle')}>Done</Button>
            </div>
          </div>
        </div>
      )}

      {phase === 'success' && paidOrder && (
        <div className="modal" role="dialog" aria-modal="true" aria-label="Payment confirmed">
          <div className="box">
            <span aria-hidden="true">✓</span>
            <h2>Payment confirmed</h2>
            <p>
              Paid <MoneyText paise={paidOrder.total_paise} /> {paidOrder.currency || 'INR'}.
              Your purchased profiles are now unlocked.
            </p>
            <div className="row">
              <Link className="btn pri" to="/employer/purchases">View purchased profiles</Link>
              <Button variant="secondary" onClick={() => setPhase('idle')}>Done</Button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
