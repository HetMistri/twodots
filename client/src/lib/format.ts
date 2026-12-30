export function formatDate(value: string | Date): string {
  const d = typeof value === 'string' ? new Date(value) : value
  return new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium' }).format(d)
}

export function formatNumber(value: number): string {
  return new Intl.NumberFormat('en-IN').format(value)
}