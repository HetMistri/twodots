import { MoneyText } from '../ui/MoneyText'
import { Button } from '../ui/Button'

/**
 * Accepts the canonical CartItem from lib/types (features/discovery/types:
 * { id:number, employee:PreviewCandidate, unit_price_paise, ... }) and the
 * legacy flat shim ({ id:string, employee_id, anonymous_label, ... }) that
 * some page batches construct.
 */
export interface CartLineItemData {
  id: number | string
  employee_id?: number | string
  anonymous_label?: string | null
  employee?: { id?: number | string; anonymous_label?: string | null } | null
  unit_price_paise: number
  version?: number
  price_version?: number
  currency?: string
}

export interface CartLineItemProps {
  item: CartLineItemData
  onRemove?(pk: number | string): void
}

export function CartLineItem({ item, onRemove }: CartLineItemProps) {
  const label =
    item.anonymous_label ??
    item.employee?.anonymous_label ??
    (item.employee_id !== undefined ? String(item.employee_id) : undefined) ??
    (item.employee?.id !== undefined ? String(item.employee.id) : undefined) ??
    'Candidate'

  return (
    <div className="card">
      <div className="spread">
        <span>{label}</span>
        <span className="row">
          <MoneyText paise={item.unit_price_paise} />
          {onRemove ? (
            <Button variant="ghost" size="sm" onClick={() => onRemove(item.id)} aria-label={`Remove ${label}`}>
              Remove
            </Button>
          ) : null}
        </span>
      </div>
    </div>
  )
}
