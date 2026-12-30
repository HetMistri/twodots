import type { CartItem } from '../../features/cart/types'
import { formatPaise } from '../../lib/money'

export function CartLineItem({ item, onRemove }: { item: CartItem; onRemove: (pk: string) => void }) {
  return (
    <li>
      <span>{item.anonymous_label ?? item.employee_id}</span>
      <span>{formatPaise(item.unit_price_paise)}</span>
      <button onClick={() => onRemove(item.id)}>Remove</button>
    </li>
  )
}