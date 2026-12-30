export interface Page<T> {
  results: T[]
  count: number
  next: string | null
  previous: string | null
}

export function isPage<T>(value: unknown): value is Page<T> {
  return (
    typeof value === 'object' &&
    value !== null &&
    Array.isArray((value as { results?: unknown }).results)
  )
}