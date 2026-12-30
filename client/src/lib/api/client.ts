import { ApiError, ThrottleError } from './errors'

const BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '/api'

let csrfToken: string | null = null
let csrfPromise: Promise<string> | null = null

async function bootstrapCsrf(): Promise<string> {
  if (csrfToken) return csrfToken
  if (csrfPromise) return csrfPromise
  csrfPromise = fetch(`${BASE}/v1/auth/csrf/`, { credentials: 'include' })
    .then(async (r) => {
      const data = (await r.json()) as { csrfToken?: string }
      csrfToken = data.csrfToken ?? null
      if (!csrfToken) throw new ApiError(r.status, 'CSRF bootstrap failed')
      return csrfToken
    })
    .finally(() => {
      csrfPromise = null
    })
  return csrfPromise
}

export function resetCsrf(): void {
  csrfToken = null
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  headers?: Record<string, string>
  idempotencyKey?: string
  signal?: AbortSignal
}

async function doFetch(path: string, opts: RequestOptions, retryCsrf: boolean): Promise<Response> {
  const method = opts.method ?? 'GET'
  const headers: Record<string, string> = { ...(opts.headers ?? {}) }
  if (opts.body !== undefined) headers['Content-Type'] = 'application/json'
  if (opts.idempotencyKey) headers['Idempotency-Key'] = opts.idempotencyKey
  if (method !== 'GET') {
    const token = await bootstrapCsrf()
    headers['X-CSRFToken'] = token
  }
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers,
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
    credentials: 'include',
    signal: opts.signal,
  })
  if (res.status === 403 && retryCsrf && method !== 'GET') {
    resetCsrf()
    return doFetch(path, opts, false)
  }
  return res
}

export async function apiRequest<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  const res = await doFetch(path, opts, true)
  if (res.status === 401) {
    window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`
    throw new ApiError(401, 'Unauthenticated')
  }
  if (res.status === 429) {
    const retryAfter = Number(res.headers.get('Retry-After') ?? 0)
    throw new ThrottleError(retryAfter)
  }
  if (res.status === 403) {
    throw new ApiError(403, 'Forbidden', 'FORBIDDEN')
  }
  if (!res.ok) {
    let detail: unknown
    try {
      detail = await res.json()
    } catch {
      detail = await res.text()
    }
    throw new ApiError(res.status, `Request failed: ${res.status}`, undefined, detail)
  }
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

export const apiClient = {
  get: <T>(path: string, opts?: RequestOptions) => apiRequest<T>(path, { ...opts, method: 'GET' }),
  post: <T>(path: string, body?: unknown, opts?: RequestOptions) =>
    apiRequest<T>(path, { ...opts, method: 'POST', body }),
  put: <T>(path: string, body?: unknown, opts?: RequestOptions) =>
    apiRequest<T>(path, { ...opts, method: 'PUT', body }),
  patch: <T>(path: string, body?: unknown, opts?: RequestOptions) =>
    apiRequest<T>(path, { ...opts, method: 'PATCH', body }),
  delete: <T>(path: string, opts?: RequestOptions) => apiRequest<T>(path, { ...opts, method: 'DELETE' }),
}