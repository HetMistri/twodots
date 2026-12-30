import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { discoveryApi } from '../../features/discovery/api'
import { checkoutApi } from '../../features/checkout/api'
import { paymentsApi } from '../../features/payments/api'
import { newIdempotencyKey } from '../../lib/api/idempotency'
import { ApiError } from '../../lib/api/errors'
import { CheckoutFocusMode } from '../../components/ui/CheckoutFocusMode'
import { VerifyingPayment } from '../../components/ui/VerifyingPayment'
import type { VerifyingState } from '../../features/checkout/types'
import { PriceChangedModal } from '../../components/ui/PriceChangedModal'
import { MoneyText } from '../../components/ui/MoneyText'
import { Button } from '../../components/ui/Button'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'
import { formatPaise } from '../../lib/money'

export default function Checkout() {
  const qc = useQueryClient()
  const navigate = useNavigate()

  const { data: cart, isLoading, isError } = useQuery({
    queryKey: ['cart'],
    queryFn: () => discoveryApi.cart(),
  })

  const [idempotencyKey, setIdempotencyKey] = useState(() => newIdempotencyKey())
  const [verifying, setVerifying] = useState<VerifyingState | null>(null)
  const [priceChange, setPriceChange] = useState<{ old: number; new: number; currency: string } | null>(null)
  const [error, setError] = useState<string | null>(null)

  const startCheckout = async (key: string) => {
    if (!cart) return
    setError(null)
    setVerifying('verifying')
    try {
      const order = await checkoutApi.createOrder(key)
      // Razorpay integration point: key delivery UNRESOLVED. Build point only.
      // If no razorpay order id, show verifying error state.
      if (!order.razorpay_order_id) {
        setVerifying('failed')
        return
      }
      // Open Razorpay checkout (integration point). In production, use window.Razorpay.
      const rzp = (window as unknown as { Razorpay?: new (opts: unknown) => { open: () => void } }).Razorpay
      if (!rzp) {
        setVerifying('failed')
        setError('Razorpay SDK not loaded')
        return
      }
      const instance = new rzp({
        key: undefined, // UNRESOLVED: server-delivered public key
        amount: order.amount_paise,
        currency: order.currency,
        order_id: order.razorpay_order_id,
        handler: async (resp: { razorpay_order_id: string; razorpay_payment_id: string; razorpay_signature: string }) => {
          setVerifying('webhook-pending')
          try {
            await paymentsApi.verify(resp)
            // refetch purchases first, then unlock
            await qc.refetchQueries({ queryKey: ['purchases'] })
            const purchases = await paymentsApi.purchases()
            const list = Array.isArray(purchases) ? purchases : (purchases as { items: unknown[] }).items ?? []
            void list
            setVerifying('confirmed')
          } catch {
            setVerifying('failed')
          }
        },
        modal: {
          ondismiss: () => setVerifying(null),
        },
      })
      instance.open()
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        const detail = e.details as { old_total_paise?: number; new_total_paise?: number; currency?: string } | undefined
        setVerifying(null)
        setPriceChange({
          old: detail?.old_total_paise ?? cart.total_paise,
          new: detail?.new_total_paise ?? cart.total_paise,
          currency: detail?.currency ?? cart.currency,
        })
        return
      }
      setVerifying('failed')
    }
  }

  if (isLoading) return <LoadingState />
  if (isError || !cart) return <ErrorState />

  return (
    <CheckoutFocusMode>
      <h1>Checkout</h1>
      <ul>
        {cart.items.map((it) => (
          <li key={it.id}>
            {it.anonymous_label ?? it.employee_id} — <MoneyText paise={it.unit_price_paise} />
          </li>
        ))}
      </ul>
      <p>Total: {formatPaise(cart.total_paise)}</p>
      {verifying && <VerifyingPayment state={verifying} />}
      {error && <p role="alert">{error}</p>}
      {!verifying && (
        <Button onClick={() => startCheckout(idempotencyKey)}>Pay now</Button>
      )}
      {priceChange && (
        <PriceChangedModal
          oldTotal={priceChange.old}
          newTotal={priceChange.new}
          currency={priceChange.currency}
          onConfirm={() => {
            const newKey = newIdempotencyKey()
            setIdempotencyKey(newKey)
            setPriceChange(null)
            startCheckout(newKey)
          }}
          onCancel={() => {
            setPriceChange(null)
            navigate('/employer/cart')
          }}
        />
      )}
    </CheckoutFocusMode>
  )
}