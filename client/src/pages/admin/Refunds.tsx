import { useState } from 'react'
import type { FormEvent } from 'react'
import { useMutation } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { MoneyText } from '../../components/ui/MoneyText'
import {
  adminApi,
  errorMessage,
  FieldError,
  firstFieldError,
  formatDateTime,
  LockedBlock,
  PageHead,
  rupeesToPaise,
  ToastView,
  useToast,
} from './shared'
import type { Refund } from './shared'

export default function Refunds() {
  const auth = useAuth()
  const canManage = auth.can('manage_refunds')
  const { toast, show, showError } = useToast()
  const [paymentId, setPaymentId] = useState('')
  const [razorpayRefundId, setRazorpayRefundId] = useState('')
  const [amountRupees, setAmountRupees] = useState('')
  const [reason, setReason] = useState('')
  const [localError, setLocalError] = useState<string | null>(null)
  const [created, setCreated] = useState<Refund | null>(null)

  const create = useMutation({
    mutationFn: (body: { payment_id: number; razorpay_refund_id: string; amount_paise: number; reason?: string }) =>
      adminApi.createRefund(body),
    onSuccess: (data) => {
      setCreated(data)
      show(`Refund intent recorded (refund #${data.id}, status ${data.status}).`)
      setRazorpayRefundId('')
      setReason('')
    },
    onError: (err) => showError(err),
  })

  const onSubmit = (e: FormEvent) => {
    e.preventDefault()
    setLocalError(null)
    const pid = Number.parseInt(paymentId, 10)
    if (!paymentId.trim() || !Number.isSafeInteger(pid) || pid < 1) {
      setLocalError('Enter a valid payment ID (positive whole number).')
      return
    }
    if (!razorpayRefundId.trim()) {
      setLocalError('Enter the Razorpay refund ID.')
      return
    }
    const paise = rupeesToPaise(amountRupees)
    if (paise === null || paise < 1) {
      setLocalError('Enter a refund amount in rupees greater than zero (up to 2 decimal places).')
      return
    }
    create.mutate({
      payment_id: pid,
      razorpay_refund_id: razorpayRefundId.trim(),
      amount_paise: paise,
      reason: reason.trim() || undefined,
    })
  }

  return (
    <div className="page">
      <PageHead
        title="Refunds"
        sub="Record a refund intent for finance. Recording an intent does not by itself move money in Razorpay."
      />
      <ToastView toast={toast} />
      {!canManage ? (
        <LockedBlock perm="manage_refunds" />
      ) : (
        <div className="grid g2" style={{ alignItems: 'start' }}>
          <div className="card">
            <h3>Record refund intent</h3>
            <p className="small mut">All money fields are handled server-side as integer paise.</p>
            <form onSubmit={onSubmit} noValidate style={{ marginTop: 16 }}>
              <div className="field">
                <Label htmlFor="refund-payment-id">Payment ID</Label>
                <Input
                  id="refund-payment-id"
                  inputMode="numeric"
                  value={paymentId}
                  onChange={(e) => setPaymentId(e.target.value)}
                  placeholder="e.g. 42"
                  error={Boolean(firstFieldError(create.error, 'payment_id'))}
                />
                <FieldError text={firstFieldError(create.error, 'payment_id')} />
              </div>
              <div className="field">
                <Label htmlFor="refund-razorpay-id">Razorpay refund ID</Label>
                <Input
                  id="refund-razorpay-id"
                  value={razorpayRefundId}
                  onChange={(e) => setRazorpayRefundId(e.target.value)}
                  placeholder="e.g. rfnd_…"
                  error={Boolean(firstFieldError(create.error, 'razorpay_refund_id'))}
                />
                <FieldError text={firstFieldError(create.error, 'razorpay_refund_id')} />
              </div>
              <div className="field">
                <Label htmlFor="refund-amount">Amount (₹)</Label>
                <Input
                  id="refund-amount"
                  inputMode="decimal"
                  value={amountRupees}
                  onChange={(e) => setAmountRupees(e.target.value)}
                  placeholder="0.00"
                  error={Boolean(firstFieldError(create.error, 'amount_paise'))}
                />
                <p className="hint">Enter rupees; it is converted to paise exactly (for example ₹10.50 = 1050 paise).</p>
                <FieldError text={firstFieldError(create.error, 'amount_paise')} />
              </div>
              <div className="field">
                <Label htmlFor="refund-reason">Reason (optional)</Label>
                <textarea
                  id="refund-reason"
                  className="inp"
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder="Why is this refund being recorded?"
                />
                <FieldError text={firstFieldError(create.error, 'reason')} />
              </div>
              {localError ? (
                <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
                  <span>{localError}</span>
                </div>
              ) : null}
              {create.isError ? (
                <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
                  <span>{errorMessage(create.error)}</span>
                </div>
              ) : null}
              <Button type="submit" disabled={create.isPending} className="w">
                {create.isPending ? 'Recording…' : 'Record refund intent'}
              </Button>
            </form>
          </div>

          <div className="stack">
            {created ? (
              <div className="card" role="status">
                <h3>Refund intent recorded</h3>
                <dl className="kv" style={{ marginTop: 12 }}>
                  <dt>Refund ID</dt>
                  <dd>#{created.id}</dd>
                  <dt>Status</dt>
                  <dd>
                    <span className="badge b-warn">{created.status}</span>
                  </dd>
                  <dt>Amount</dt>
                  <dd>
                    <MoneyText paise={created.amount_paise} />
                  </dd>
                  <dt>Razorpay refund ID</dt>
                  <dd>{created.razorpay_refund_id}</dd>
                  <dt>Payment ID</dt>
                  <dd>#{created.payment_id}</dd>
                  <dt>Created</dt>
                  <dd>{formatDateTime(created.created_at)}</dd>
                </dl>
                <div className="alert a-warn" style={{ marginTop: 16 }}>
                  <span>
                    This records a refund intent for finance to execute in Razorpay. It does not by itself move
                    money or revoke access.
                  </span>
                </div>
              </div>
            ) : null}
            <div className="card">
              <h3>Refund history</h3>
              <p className="small mut" style={{ marginTop: 8 }}>
                Refund history listing is not available yet. Recently recorded intents appear here after you
                submit the form.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
