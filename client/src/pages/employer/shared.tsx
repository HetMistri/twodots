import { useEffect, useRef, useState } from 'react'
import { ApiError } from '../../lib/api/errors'

/**
 * Employer-pages-local helpers (owned by FE-EMPLOYER-002).
 *
 * The frozen task contract describes richer feature wrappers than the ones
 * currently present under features/** (string ids, header-style checkout,
 * array-only payment lists). Those files are outside this task's ownership,
 * so these pages normalize the real backend payloads defensively: DRF Page
 * envelopes ({count,next,previous,results}), plain arrays, and {items}
 * envelopes are all accepted, and error codes are read from the standard
 * {code,message,fields} envelope carried in ApiError.details.
 */

export interface PageResult<T> {
  results: T[]
  count: number
  next: string | null
  previous: string | null
}

export function normalizePage<T>(data: unknown): PageResult<T> {
  if (Array.isArray(data)) {
    return { results: data as T[], count: data.length, next: null, previous: null }
  }
  if (data && typeof data === 'object') {
    const obj = data as Record<string, unknown>
    const results = (obj.results ?? obj.items) as T[] | undefined
    if (Array.isArray(results)) {
      return {
        results,
        count: typeof obj.count === 'number' ? obj.count : results.length,
        next: (obj.next as string | null) ?? null,
        previous: (obj.previous as string | null) ?? null,
      }
    }
  }
  return { results: [], count: 0, next: null, previous: null }
}

/* ---- Backend payload shapes (verified against server serializers) ---- */

export interface BackendPreview {
  id: number
  anonymous_label: string
  headline?: string | null
  city?: string | null
  experience_months?: number | null
  category?: string | null
  skills?: string[]
  price_paise?: number | null
}

export interface BackendCartItem {
  id: number
  employee: BackendPreview
  profile_price_id?: number
  price_version?: number
  unit_price_paise: number
  currency?: string
  added_at?: string
}

export interface BackendCart {
  id: number | null
  items: BackendCartItem[]
  total_paise: number
  currency: string
}

export interface BackendOrderListItem {
  id: number
  total_paise: number
  currency: string
  status: string
  razorpay_order_id?: string | null
  razorpay_payment_id?: string | null
  created_at: string
  updated_at?: string
}

export interface BackendOrderItem {
  id: number
  employee_id: number
  employee_name: string
  category_label?: string | null
  subcategory_label?: string | null
  price_version?: number
  unit_price_paise: number
  currency?: string
}

export interface BackendOrderDetail extends BackendOrderListItem {
  idempotency_key?: string
  items: BackendOrderItem[]
}

export interface BackendPurchase {
  id: number
  employee_id: number
  employee_name: string
  order_id: number | null
  price_paise: number
  status: string
  created_at: string
}

export interface BackendDownload {
  id: number
  employee_id: number
  cv_version: number
  downloaded_at: string
}

export interface BackendTicket {
  id: number
  subject: string
  description: string
  category: string
  status: string
  priority: string
  created_at: string
  updated_at?: string
}

/* ---- Error extraction ---- */

export interface ErrorInfo {
  status: number
  code: string
  message: string
  fields: Record<string, string>
}

function flattenFields(raw: unknown): Record<string, string> {
  const out: Record<string, string> = {}
  if (!raw || typeof raw !== 'object') return out
  for (const [k, v] of Object.entries(raw as Record<string, unknown>)) {
    if (Array.isArray(v)) out[k] = v.map(String).join(' ')
    else if (v && typeof v === 'object') out[k] = JSON.stringify(v)
    else out[k] = String(v)
  }
  return out
}

export function errorInfo(err: unknown): ErrorInfo {
  if (err instanceof ApiError) {
    const details = (err.details ?? {}) as Record<string, unknown>
    const envelope = (
      details.error && typeof details.error === 'object' ? details.error : details
    ) as Record<string, unknown>
    const code = typeof envelope.code === 'string' ? envelope.code : (err.code ?? '')
    const message =
      typeof envelope.message === 'string' && envelope.message
        ? envelope.message
        : err.message && !/^Request failed:/.test(err.message)
          ? err.message
          : ''
    return { status: err.status, code, message, fields: flattenFields(envelope.fields) }
  }
  if (err instanceof Error) return { status: 0, code: '', message: err.message, fields: {} }
  return { status: 0, code: '', message: '', fields: {} }
}

export function errorMessage(err: unknown, fallback = 'Something went wrong. Please try again.'): string {
  const info = errorInfo(err)
  return info.message || fallback
}

/* ---- Toast (local; no global toast provider exists in the shell) ---- */

export interface ToastState {
  kind: 'success' | 'error'
  text: string
}

export function useLocalToast() {
  const [toast, setToast] = useState<ToastState | null>(null)
  const timer = useRef<number | null>(null)
  useEffect(() => () => {
    if (timer.current) window.clearTimeout(timer.current)
  }, [])
  const show = (text: string, kind: ToastState['kind'] = 'success') => {
    setToast({ kind, text })
    if (timer.current) window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => setToast(null), 4500)
  }
  const showError = (err: unknown, fallback?: string) =>
    show(errorMessage(err, fallback), 'error')
  return { toast, show, showError }
}

export function ToastView({ toast }: { toast: ToastState | null }) {
  if (!toast) return null
  return (
    <div className={toast.kind === 'error' ? 'toast b-err' : 'toast'} role="status" aria-live="polite">
      {toast.text}
    </div>
  )
}

/* ---- Misc ---- */

export function initials(label: string): string {
  const parts = label.trim().split(/\s+/).filter(Boolean)
  if (parts.length === 0) return '?'
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[1][0]).toUpperCase()
}

export function formatDateTime(value?: string | null): string {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return value
  return new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(d)
}

export function formatDateOnly(value?: string | null): string {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return value
  return new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium' }).format(d)
}
