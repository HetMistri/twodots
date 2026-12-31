/* Money is integer paise (INR) end to end; never floats from the API.
 * null/undefined prices (unpriced candidates) render as an em dash. */

export function formatPaise(paise: number | null | undefined, currency = 'INR'): string {
  if (paise === null || paise === undefined) return '\u2014'
  const value = paise / 100
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
  }).format(value)
}

export function formatPaiseCompact(paise: number | null | undefined): string {
  if (paise === null || paise === undefined) return '\u2014'
  return formatPaise(paise)
}
