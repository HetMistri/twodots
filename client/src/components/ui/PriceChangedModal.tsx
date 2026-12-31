import { Modal } from './Modal'
import { MoneyText } from './MoneyText'
import { Button } from './Button'

export interface PriceChangedModalProps {
  /** New frozen shape: controlled visibility. Legacy callers omit it (rendered only while mounted). */
  open?: boolean
  /** New frozen shape: free-form explanation shown in the warning alert. */
  message?: string
  /** Legacy shape: previous cart total in paise. */
  oldTotal?: number
  /** Legacy shape: revised cart total in paise. */
  newTotal?: number
  /** Legacy shape: currency label next to the totals (display only). */
  currency?: string
  onConfirm: () => void
  onCancel: () => void
}

export function PriceChangedModal({
  open = true,
  message,
  oldTotal,
  newTotal,
  currency,
  onConfirm,
  onCancel,
}: PriceChangedModalProps) {
  return (
    <Modal open={open} onClose={onCancel} title="Price changed">
      <div className="alert a-warn" style={{ marginBottom: 16 }}>
        <div>
          {message ? <p>{message}</p> : null}
          {typeof oldTotal === 'number' ? (
            <p>
              Old total: <MoneyText paise={oldTotal} />
              {currency ? ` ${currency}` : ''}
            </p>
          ) : null}
          {typeof newTotal === 'number' ? (
            <p>
              New total: <MoneyText paise={newTotal} />
              {currency ? ` ${currency}` : ''}
            </p>
          ) : null}
          {!message && typeof oldTotal !== 'number' && typeof newTotal !== 'number' ? (
            <p>The price of an item in your cart has changed. Review the new total before continuing.</p>
          ) : null}
        </div>
      </div>
      <div className="row">
        <Button onClick={onConfirm}>Confirm new price</Button>
        <Button variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </Modal>
  )
}
