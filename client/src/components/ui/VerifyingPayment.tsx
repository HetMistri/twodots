import type { VerifyingState } from '../../features/checkout/types'

const COPY: Record<VerifyingState, string> = {
  verifying: 'Verifying your payment...',
  'webhook-pending': 'Waiting for confirmation... don\'t pay again',
  failed: 'Payment failed. Your cart is unchanged.',
  confirmed: 'Payment confirmed. Unlocking...',
}

export function VerifyingPayment({ state }: { state: VerifyingState }) {
  return (
    <div className="verifying-payment" role="status" aria-live="polite">
      <p>{COPY[state]}</p>
    </div>
  )
}