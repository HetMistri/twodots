export function MoneyText({ paise }: { paise: number }) {
  const whole = Number.isInteger(paise) && paise % 100 === 0
  const formatted = new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: whole ? 0 : 2,
    maximumFractionDigits: whole ? 0 : 2,
  }).format(paise / 100)
  return (
    <span className="price num">{formatted}</span>
  )
}
