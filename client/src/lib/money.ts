export function formatPaise(paise: number, currency = 'INR'): string {
  const value = paise / 100
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
  }).format(value)
}

export function formatPaiseCompact(paise: number): string {
  return formatPaise(paise)
}