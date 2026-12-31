import { ApiError, ThrottleError } from './errors'
import type { ErrorEnvelope } from './errors'

/* BASE is VITE_API_BASE_URL (default "/api"), trailing slashes stripped.
 * All paths passed to helpers are absolute from the API root, e.g. "/v1/auth/me". */
export const BASE = ((import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '/api').replace(/\/+$/, '')

let csrfToken: string | null = null
let csrfPromise: Promise<string> | null = null

async function bootstrapCsrf(): Promise<string> {
  if (csrfToken) return csrfToken
  if (csrfPromise) return csrfPromise
  csrfPromise = fetch(`${BASE}/v1/auth/csrf/`, { credentials: 'include' })
    .then(async (r) => {
      const data = (await r.json().catch(() => null)) as { csrfToken?: string } | null
      csrfToken = data?.csrfToken ?? null
      if (!csrfToken) throw new ApiError(r.status, 'Could not initialise session security token.')
      return csrfToken
    })
    .finally(() => {
      csrfPromise = null
    })
  return csrfPromise
}

export function resetCsrf(): void {
  csrfToken = null
  csrfPromise = null
}

/* CSRF-failure detection on a CLONED response so the original body remains
 * readable for error parsing. Only 403s whose code/message/detail mentions
 * CSRF are retried (once); genuine permission 403s are never retried. */
async function isCsrfFailure(res: Response): Promise<boolean> {
  try {
    const body = (await res.clone().json()) as ErrorEnvelope | null
    if (!body) return false
    const haystack = `${body.code ?? ''} ${body.message ?? ''} ${body.detail ?? ''}`.toLowerCase()
    return haystack.includes('csrf')
  } catch {
    return false
  }
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  headers?: Record<string, string>
  idempotencyKey?: string
  signal?: AbortSignal
}

function isFormData(body: unknown): body is FormData {
  return typeof FormData !== 'undefined' && body instanceof FormData
}

async function doFetch(path: string, opts: RequestOptions, retryCsrf: boolean): Promise<Response> {
  const method = opts.method ?? 'GET'
  const headers: Record<string, string> = { ...(opts.headers ?? {}) }
  const form = isFormData(opts.body)
  if (opts.body !== undefined && !form) headers['Content-Type'] = 'application/json'
  if (opts.idempotencyKey) headers['Idempotency-Key'] = opts.idempotencyKey
  if (method !== 'GET') {
    headers['X-CSRFToken'] = await bootstrapCsrf()
  }
  const bodyValue: BodyInit | undefined =
    opts.body === undefined ? undefined : form ? (opts.body as FormData) : JSON.stringify(opts.body)
  const res = await fetch(`${BASE}${path}`, {
    method,
    headers,
    body: bodyValue,
    credentials: 'include',
    signal: opts.signal,
  })
  if (res.status === 403 && retryCsrf && method !== 'GET' && (await isCsrfFailure(res))) {
    resetCsrf()
    return doFetch(path, opts, false)
  }
  return res
}

async function parseJsonSafe(res: Response): Promise<unknown> {
  try {
    return await res.json()
  } catch {
    return undefined
  }
}

/** Build an ApiError from the flat backend envelope {code,message,fields?}. */
async function toApiError(res: Response): Promise<ApiError> {
  const body = (await parseJsonSafe(res)) as ErrorEnvelope | string | null
  let code: string | undefined
  let message: string | undefined
  let fields: Record<string, string[]> | undefined
  if (body && typeof body === 'object') {
    code = typeof body.code === 'string' ? body.code : undefined
    message = body.message ?? body.detail
    fields = body.fields
  } else if (typeof body === 'string') {
    message = body
  }
  if (res.status === 429) {
    const retryAfter = Number(res.headers.get('Retry-After') ?? 0) || undefined
    return new ThrottleError(retryAfter, message, code, fields)
  }
  return new ApiError(
    res.status,
    message ?? `Request failed (${res.status}). Please try again.`,
    code,
    fields,
    body ?? undefined,
  )
}

/* NOTE: 401s are thrown, never redirected here. AuthContext/guards own
 * unauthenticated handling so public pages and login flows stay intact. */
export async function apiRequest<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  const res = await doFetch(path, opts, true)
  if (!res.ok) throw await toApiError(res)
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

export function postForm<T>(path: string, data: FormData, opts: Omit<RequestOptions, 'method' | 'body'> = {}): Promise<T> {
  return apiRequest<T>(path, { ...opts, method: 'POST', body: data })
}

/** GET a file (e.g. CSV export) and trigger a browser download. */
export async function downloadFile(path: string, filename: string): Promise<void> {
  const res = await fetch(`${BASE}${path}`, { credentials: 'include' })
  if (!res.ok) throw await toApiError(res)
  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  try {
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    a.remove()
  } finally {
    URL.revokeObjectURL(url)
  }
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
  postForm,
  downloadFile,
}
