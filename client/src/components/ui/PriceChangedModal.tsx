import { MoneyText } from './MoneyText'
import { Button } from './Button'

export function PriceChangedModal({
  oldTotal,
  newTotal,
  currency,
  onConfirm,
  onCancel,
}: {
  oldTotal: number
  newTotal: number
  currency: string
  onConfirm: () => void
  onCancel: () => void
}) {
  return (
    <div className="price-changed-modal" role="dialog" aria-modal="true">
      <h2>Price changed</h2>
      <p>
        Old total: <MoneyText paise={oldTotal} /> {currency}
      </p>
      <p>
        New total: <MoneyText paise={newTotal} /> {currency}
      </p>
      <div>
        <Button onClick={onConfirm}>Confirm new price</Button>
        <Button variant="secondary" onClick={onCancel}>Cancel</Button>
      </div>
    </div>
  )
}