/* Backend pagination: DRF PageNumberPagination (default 20, max 50).
 * Most list endpoints return Page<T>; audit-logs return ManualPage<T>
 * (count+results only) and a few admin/employee lists are raw arrays. */

export interface Page<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export interface ManualPage<T> {
  count: number
  results: T[]
}

export interface PageParams {
  page: number
  page_size: number
}

/** Query params for paginated endpoints. pageSize is clamped to 1..50. */
export function pageParams(page = 1, pageSize = 20): PageParams {
  const safePage = Number.isFinite(page) && page >= 1 ? Math.floor(page) : 1
  const safeSize = Number.isFinite(pageSize) ? Math.min(50, Math.max(1, Math.floor(pageSize))) : 20
  return { page: safePage, page_size: safeSize }
}

export function isPage<T>(value: unknown): value is Page<T> {
  return (
    typeof value === 'object' &&
    value !== null &&
    Array.isArray((value as { results?: unknown }).results) &&
    'count' in (value as Record<string, unknown>)
  )
}
