import { Loader2 } from 'lucide-react'
import { Modal } from './Modal'
import type { VerifyingState } from '../../lib/types'

const COPY: Record<VerifyingState, string> = {
  verifying: 'Verifying your payment…',
  'webhook-pending': "Waiting for confirmation… don't pay again.",
  failed: 'Payment failed. Your cart is unchanged.',
  confirmed: 'Payment confirmed. Unlocking…',
}

/**
 * Payment-verification dialog built on Modal. Non-dismissible until the
 * surrounding page clears the state (renders nothing when state is null
 * at the call site, per legacy usage: `{verifying && <VerifyingPayment/>}`).
 */
export function VerifyingPayment({ state }: { state: VerifyingState }) {
  const settled = state === 'failed' || state === 'confirmed'
  return (
    <Modal open onClose={() => undefined} title="Verifying payment" ariaLabel="Verifying payment">
      <div role="status" aria-live="polite" style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
        {settled ? null : <Loader2 className="ic spin" aria-hidden="true" />}
        <p>{COPY[state]}</p>
      </div>
    </Modal>
  )
}
