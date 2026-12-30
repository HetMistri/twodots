import { formatPaise } from '../../lib/money'

export function MoneyText({ paise }: { paise: number }) {
  return <span className="money">{formatPaise(paise)}</span>
}