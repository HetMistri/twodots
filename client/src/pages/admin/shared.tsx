import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { Lock } from 'lucide-react'
import { apiClient } from '../../lib/api/client'
import { ApiError } from '../../lib/api/errors'
import { Button } from '../../components/ui/Button'

/*
 * Local foundation for admin + ticket pages.
 *
 * The frozen task contract describes the REAL backend API. The scaffold
 * files under features/** disagree with that contract (wrong HTTP methods
 * and paths, e.g. PUT /v1/admin/categories instead of PATCH
 * /v1/catalog/categories), so these pages call apiClient directly with the
 * verified backend paths. features/** is outside this task's owned scope.
 */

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

export interface AdminUserList {
  id: number
  email: string
  full_name: string
  role: string
  is_active: boolean
  last_login: string | null
  date_joined: string
  headline: string | null
  company_name: string | null
}

export interface AvailablePermission {
  id: number
  codename: string
  description: string
}

export interface UserDetail extends AdminUserList {
  group_ids: number[]
  direct_permission_ids: number[]
  available_permissions: AvailablePermission[]
  deletion_scheduled_at: string | null
  deletion_reason: string
  [key: string]: unknown
}

export interface PermissionGroup {
  id: number
  name: string
  codenames: string[]
}

export interface Subadmin {
  id: number
  email: string
  full_name: string
  is_active: boolean
  group_ids: number[]
  codenames?: string[]
}

export interface AuditItem {
  id: number
  action_code: string
  actor_id: number | null
  target_type: string
  target_id: string | number | null
  metadata: Record<string, unknown>
  created_at: string
}

export interface DashboardSummary {
  generated_at: string
  counts: {
    employees: number
    employers: number
    orders: number
    payments: number
    refunds: number
    entitlements: number
  }
  order_status_counts: Record<string, number>
  payment_status_counts: Record<string, number>
  refund_status_counts: Record<string, number>
  refunded_amount_paise: number
  recent_activity: Array<{
    type: string
    id: number
    status: string
    amount_paise: number
    created_at: string
  }>
}

export interface AdminOrderItem {
  employee_id: number
  category_label: string
  subcategory_label: string
  price_version: number
  unit_price_paise: number
  currency: string
}

export interface AdminOrder {
  id: number
  employer_id: number
  employer_name: string
  employer_company: string
  items: AdminOrderItem[]
  item_count: number
  total_paise: number
  currency: string
  status: string
  payment_status: string | null
  razorpay_order_id: string | null
  razorpay_payment_id: string | null
  created_at: string
}

export interface AdminPayment {
  id: number
  order_id: number
  employer_name: string
  employer_company: string
  razorpay_payment_id: string | null
  amount_paise: number
  currency: string
  status: string
  verified_at: string | null
  created_at: string
}

export interface AdminPurchase {
  id: number
  employee_id: number
  employer_name: string
  employer_company: string
  order_id: number
  category_label: string
  subcategory_label: string
  price_paise: number
  status: string
  created_at: string
  download_count: number
  latest_downloaded_cv_version: number | null
}

export interface AdminDownload {
  id: number
  employee_id: number
  employer_name: string
  employer_company: string
  order_id: number
  entitlement_id: number
  cv_version: number
  created_at: string
}

export interface Ticket {
  id: number
  user: number
  user_email: string
  subject: string
  description: string
  category: string
  status: string
  priority: string
  assigned_to: number | null
  assigned_to_email: string | null
  resolved_at: string | null
  created_at: string
  updated_at: string
}

export interface TicketMessage {
  id: number
  ticket: number
  author: number
  author_email: string
  body: string
  is_internal: boolean
  created_at: string
  updated_at: string
}

export interface TicketAttachment {
  id: number
  ticket: number
  message: number | null
  file_name: string
  file_key: string
  file_size: number
  content_type: string
  uploaded_by: number
  uploaded_by_email: string
  created_at: string
}

export interface TicketEvent {
  id: number
  ticket: number
  actor: number | null
  actor_email: string | null
  event_type: string
  description: string
  metadata: Record<string, unknown>
  created_at: string
}

export interface Category {
  id: number
  name: string
  slug: string
  is_active: boolean
  subcategories: Subcategory[]
}

export interface Subcategory {
  id: number
  name: string
  slug: string
  category: number
  is_active: boolean
}

export interface Skill {
  id: number
  name: string
  slug: string
  is_active: boolean
}

export interface Price {
  id: number
  scope_type: 'category' | 'subcategory'
  category: number | null
  subcategory: number | null
  category_name: string | null
  subcategory_name: string | null
  price_paise: number
  currency: string
  effective_from: string
  is_active: boolean
  version: number
  changed_by: number | string | null
  created_at: string
  updated_at: string
}

export interface PlatformSettings {
  id: number
  cv_max_size_bytes: number
  ticket_attachment_max_size_bytes: number
  allowed_cv_types: string[]
  support_email: string
  ticket_attachments_enabled: boolean
  ticket_sla_note: string
  updated_at: string
}

export interface SettingRevision {
  revision: number
  values: Record<string, unknown>
  changed_keys: string[]
  changed_by: number | string | null
  change_reason: string
  changed_at: string
}

export interface Refund {
  id: number
  razorpay_refund_id: string
  amount_paise: number
  status: string
  reason: string
  order_id: number | null
  payment_id: number
  initiated_by_id: number | null
  created_at: string
  updated_at: string
}

export const PERMISSION_CATALOGUE: string[] = [
  'view_employers',
  'manage_employers',
  'view_employees',
  'manage_employees',
  'manage_categories',
  'manage_profile_prices',
  'view_orders',
  'view_payments',
  'view_purchases',
  'manage_refunds',
  'manage_platform_settings',
  'view_downloads',
  'manage_permission_groups',
  'manage_subadmins',
  'manage_users',
  'view_users',
  'export_user_data',
  'request_user_deletion',
  'view_audit_logs',
  'view_tickets',
  'manage_tickets',
  'assign_tickets',
  'view_ticket_internal_notes',
]

export function prettifyCodename(codename: string): string {
  return codename
    .split('_')
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(' ')
}

function qs(params: Record<string, string | number | undefined>): string {
  const parts: string[] = []
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== '') parts.push(`${encodeURIComponent(k)}=${encodeURIComponent(String(v))}`)
  }
  return parts.length ? `?${parts.join('&')}` : ''
}

export function pageResults<T>(data: unknown): T[] {
  if (Array.isArray(data)) return data as T[]
  const o = data as { results?: T[]; items?: T[] } | null
  return o?.results ?? o?.items ?? []
}

function isRecord(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null
}

/* ---------- error helpers ---------- */

interface ErrorEnvelope {
  code?: string
  message?: string
  fields?: Record<string, string | string[]>
}

function envelopeOf(err: unknown): ErrorEnvelope | null {
  if (err instanceof ApiError) {
    if (isRecord(err.details)) return err.details as ErrorEnvelope
    return { message: err.message, code: err.code }
  }
  if (isRecord(err)) {
    const nested = (err as { details?: unknown }).details
    if (isRecord(nested)) return nested as ErrorEnvelope
    return err as ErrorEnvelope
  }
  return null
}

export function errorMessage(err: unknown): string {
  const env = envelopeOf(err)
  if (env?.message) return env.message
  if (err instanceof ApiError) {
    if (err.status === 403) return 'You do not have permission to perform this action.'
    return err.message || 'Request failed.'
  }
  if (err instanceof Error) return err.message
  return 'Something went wrong. Please try again.'
}

export function firstFieldError(err: unknown, field?: string): string | null {
  const env = envelopeOf(err)
  const fields = env?.fields
  if (!fields) return null
  if (field) {
    const v = fields[field]
    if (Array.isArray(v)) return v[0] ?? null
    return v ?? null
  }
  for (const v of Object.values(fields)) {
    if (Array.isArray(v) && v[0]) return v[0]
    if (typeof v === 'string' && v) return v
  }
  return null
}

export function isForbidden(err: unknown): boolean {
  return err instanceof ApiError && err.status === 403
}

export function isStatus(err: unknown, status: number): boolean {
  return err instanceof ApiError && err.status === status
}

/* ---------- money / misc formatting ---------- */

/** Parse a rupee input string into integer paise without float drift. */
export function rupeesToPaise(raw: string): number | null {
  const cleaned = raw.replace(/[₹,\s]/g, '')
  if (!cleaned) return null
  const m = /^(\d+)(?:\.(\d{1,2}))?$/.exec(cleaned)
  if (!m) return null
  const rupees = Number.parseInt(m[1], 10)
  const paisePart = m[2] ? Number.parseInt(m[2].padEnd(2, '0'), 10) : 0
  const total = rupees * 100 + paisePart
  return Number.isSafeInteger(total) ? total : null
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return value
  return d.toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })
}

export function formatDateOnly(value: string | null | undefined): string {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return value
  return d.toLocaleDateString('en-IN', { dateStyle: 'medium' })
}

export function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes)) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export function slugify(name: string): string {
  return name
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
}

/* ---------- small UI ---------- */

export function PageHead({
  title,
  sub,
  children,
}: {
  title: string
  sub?: string
  children?: ReactNode
}) {
  return (
    <div className="pagehead">
      <div>
        <h1>{title}</h1>
        {sub ? <p className="sub">{sub}</p> : null}
      </div>
      {children ? <div className="acts">{children}</div> : null}
    </div>
  )
}

export function LockedBlock({ perm, message }: { perm: string; message?: string }) {
  return (
    <div className="lockbox" role="note">
      <Lock className="ic lg" aria-hidden="true" />
      <p style={{ marginTop: 8 }}>
        {message ?? <>Requires <span className="pcode">{perm}</span> permission</>}
      </p>
      <p className="small">Ask a superadmin to grant this permission to your account or group.</p>
    </div>
  )
}

export function Modal({
  title,
  open,
  onClose,
  children,
  wide,
}: {
  title: string
  open: boolean
  onClose: () => void
  children: ReactNode
  wide?: boolean
}) {
  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [open, onClose])

  if (!open) return null
  return (
    <div className="scrim" onClick={onClose}>
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={title}
        onClick={(e) => e.stopPropagation()}
      >
        <div className={wide ? 'box wide' : 'box'}>
          <div className="spread" style={{ marginBottom: 16 }}>
            <h2>{title}</h2>
            <button type="button" className="btn ghost sm" onClick={onClose} aria-label="Close dialog">
              Close
            </button>
          </div>
          {children}
        </div>
      </div>
    </div>
  )
}

export interface ToastState {
  kind: 'success' | 'error'
  text: string
}

export function useToast() {
  const [toast, setToast] = useState<ToastState | null>(null)
  const timer = useRef<number | null>(null)
  const show = (text: string, kind: ToastState['kind'] = 'success') => {
    setToast({ kind, text })
    if (timer.current) window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => setToast(null), 4500)
  }
  const showError = (err: unknown, fallback?: string) => {
    show(fallback ?? errorMessage(err), 'error')
  }
  useEffect(() => () => {
    if (timer.current) window.clearTimeout(timer.current)
  }, [])
  return { toast, show, showError }
}

export function ToastView({ toast }: { toast: ToastState | null }) {
  if (!toast) return null
  return (
    <div className="toast" role="status" aria-live="polite">
      <span aria-hidden="true">{toast.kind === 'success' ? '✓' : '!'}</span>
      <span>{toast.text}</span>
    </div>
  )
}

export function FieldError({ text }: { text: string | null }) {
  if (!text) return null
  return (
    <p className="err" role="alert">
      {text}
    </p>
  )
}

export function ConfirmActions({
  onCancel,
  onConfirm,
  confirmLabel = 'Confirm',
  pending,
  danger,
}: {
  onCancel: () => void
  onConfirm: () => void
  confirmLabel?: string
  pending?: boolean
  danger?: boolean
}) {
  return (
    <div className="row" style={{ justifyContent: 'flex-end', marginTop: 16 }}>
      <Button variant="ghost" onClick={onCancel} disabled={pending}>
        Cancel
      </Button>
      <Button variant={danger ? 'danger' : 'primary'} onClick={onConfirm} disabled={pending}>
        {pending ? 'Working…' : confirmLabel}
      </Button>
    </div>
  )
}

/* ---------- API wrappers (frozen contract, real backend paths) ---------- */

export const adminApi = {
  dashboardSummary: () => apiClient.get<DashboardSummary>('/v1/admin/dashboard/summary'),
  orders: (params?: { page?: number; page_size?: number; search?: string }) =>
    apiClient.get<Page<AdminOrder>>(`/v1/admin/orders${qs(params ?? {})}`),
  payments: (params?: { page?: number; page_size?: number; search?: string }) =>
    apiClient.get<Page<AdminPayment>>(`/v1/admin/payments${qs(params ?? {})}`),
  purchases: (params?: { page?: number; page_size?: number; search?: string }) =>
    apiClient.get<Page<AdminPurchase>>(`/v1/admin/purchases${qs(params ?? {})}`),
  downloads: (params?: { page?: number; page_size?: number; search?: string }) =>
    apiClient.get<Page<AdminDownload>>(`/v1/admin/downloads${qs(params ?? {})}`),
  users: (params?: { role?: string; search?: string }) =>
    apiClient.get<AdminUserList[]>(`/v1/admin/users${qs({ role: params?.role, search: params?.search })}`),
  userDetail: (id: number) => apiClient.get<UserDetail>(`/v1/admin/users/${id}`),
  banUser: (id: number, body?: { reason?: string }) =>
    apiClient.patch<{ id: number; email: string; is_active: boolean }>(`/v1/admin/users/${id}/ban`, body ?? {}),
  reactivateUser: (id: number) =>
    apiClient.patch<{ id: number; email: string; is_active: boolean }>(`/v1/admin/users/${id}/reactivate`, {}),
  setUserGroups: (id: number, body: { group_ids: number[] }) =>
    apiClient.patch<{ id: number; group_ids: number[] }>(`/v1/admin/users/${id}/groups`, body),
  setUserPermissions: (id: number, body: { permission_ids: number[] }) =>
    apiClient.patch<{ id: number; codenames: string[] }>(`/v1/admin/users/${id}/permissions`, body),
  userActivity: (id: number, page = 1) =>
    apiClient.get<ManualPage<AuditItem>>(`/v1/admin/users/${id}/activity${qs({ page })}`),
  exportUserCsv: async (id: number): Promise<void> => {
    const base = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '/api'
    const res = await fetch(`${base}/v1/admin/users/${id}/export-csv`, { credentials: 'include' })
    if (!res.ok) throw new ApiError(res.status, errorMessageFromStatus(res.status))
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `user_${id}_profile.csv`
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  },
  requestUserDeletion: (id: number, body?: { reason?: string }) =>
    apiClient.post<{ detail: string; status: string }>(`/v1/admin/users/${id}/deletion-request`, body ?? {}),
  groups: () => apiClient.get<PermissionGroup[]>('/v1/admin/groups'),
  createGroup: (body: { name: string; codenames?: string[] }) =>
    apiClient.post<PermissionGroup>('/v1/admin/groups', body),
  updateGroup: (id: number, body: { name?: string; codenames?: string[] }) =>
    apiClient.patch<PermissionGroup>(`/v1/admin/groups/${id}`, body),
  deleteGroup: (id: number) => apiClient.delete<void>(`/v1/admin/groups/${id}`),
  subadmins: () => apiClient.get<Subadmin[]>('/v1/admin/subadmins'),
  createSubadmin: (body: { email: string; full_name: string; password?: string; group_ids?: number[] }) =>
    apiClient.post<Subadmin>('/v1/admin/subadmins', body),
  updateSubadmin: (id: number, body: { is_active?: boolean; group_ids?: number[] }) =>
    apiClient.patch<Subadmin>(`/v1/admin/subadmins/${id}`, body),
  inviteSubadmin: (body: { email: string; full_name: string }) =>
    apiClient.post<{ detail: string }>('/v1/admin/subadmins/invite', body),
  auditLogs: (params?: { action?: string; page?: number; page_size?: number }) =>
    apiClient.get<ManualPage<AuditItem>>(
      `/v1/admin/audit-logs${qs({ action: params?.action, page: params?.page, page_size: params?.page_size })}`,
    ),
  createRefund: (body: { payment_id: number; razorpay_refund_id: string; amount_paise: number; reason?: string }) =>
    apiClient.post<Refund>('/v1/payments/refunds', body),
  settings: () => apiClient.get<PlatformSettings>('/v1/platform/settings'),
  updateSettings: (body: Partial<PlatformSettings>) =>
    apiClient.patch<{ settings: PlatformSettings; revision: number }>('/v1/platform/settings', body),
  revisions: (page = 1) =>
    apiClient.get<Page<SettingRevision>>(`/v1/platform/settings/revisions${qs({ page })}`),
  revisionDetail: (n: number) => apiClient.get<SettingRevision>(`/v1/platform/settings/revisions/${n}`),
}

function errorMessageFromStatus(status: number): string {
  if (status === 403) return 'You do not have permission to perform this action.'
  return `Request failed: ${status}`
}

export const catalogApi = {
  categories: (params?: { is_active?: string; page?: number }) =>
    apiClient.get<Page<Category>>(`/v1/catalog/categories${qs({ is_active: params?.is_active, page: params?.page })}`),
  createCategory: (body: { name: string; slug: string; is_active?: boolean }) =>
    apiClient.post<Category>('/v1/catalog/categories', body),
  updateCategory: (id: number, patch: { name?: string; slug?: string; is_active?: boolean }) =>
    apiClient.patch<Category>(`/v1/catalog/categories/${id}`, patch),
  subcategories: (params?: { is_active?: string; page?: number }) =>
    apiClient.get<Page<Subcategory>>(
      `/v1/catalog/subcategories${qs({ is_active: params?.is_active, page: params?.page })}`,
    ),
  createSubcategory: (body: { name: string; slug: string; category: number; is_active?: boolean }) =>
    apiClient.post<Subcategory>('/v1/catalog/subcategories', body),
  updateSubcategory: (id: number, patch: { name?: string; category?: number; is_active?: boolean; slug?: string }) =>
    apiClient.patch<Subcategory>(`/v1/catalog/subcategories/${id}`, patch),
  skills: (params?: { is_active?: string; page?: number }) =>
    apiClient.get<Page<Skill>>(`/v1/catalog/skills${qs({ is_active: params?.is_active, page: params?.page })}`),
  createSkill: (body: { name: string; slug: string; is_active?: boolean }) =>
    apiClient.post<Skill>('/v1/catalog/skills', body),
  updateSkill: (id: number, patch: { name?: string; is_active?: boolean; slug?: string }) =>
    apiClient.patch<Skill>(`/v1/catalog/skills/${id}`, patch),
}

export const pricingApi = {
  list: (params?: { scope_type?: string; page?: number }) =>
    apiClient.get<Page<Price>>(
      `/v1/pricing/profile-prices${qs({ scope_type: params?.scope_type, page: params?.page })}`,
    ),
  create: (body: {
    scope_type: 'category' | 'subcategory'
    category?: number | null
    subcategory?: number | null
    price_paise: number
    effective_from: string
  }) => apiClient.post<Price>('/v1/pricing/profile-prices', body),
  retire: (id: number) => apiClient.patch<Price>(`/v1/pricing/profile-prices/${id}`, { is_active: false }),
}

export const ticketsApi = {
  list: (page = 1) => apiClient.get<Page<Ticket>>(`/v1/tickets/${qs({ page })}`),
  create: (body: { subject: string; description: string; category?: string; priority?: string }) =>
    apiClient.post<Ticket>('/v1/tickets/', body),
  detail: (id: number) => apiClient.get<Ticket>(`/v1/tickets/${id}`),
  update: (id: number, body: { status?: string; priority?: string }) =>
    apiClient.patch<Ticket>(`/v1/tickets/${id}`, body),
  assign: (id: number, body: { staff_id: number }) =>
    apiClient.post<Ticket>(`/v1/tickets/${id}/assign`, body),
  messages: (id: number) => apiClient.get<Page<TicketMessage> | TicketMessage[]>(`/v1/tickets/${id}/messages`),
  createMessage: (id: number, body: { body: string; is_internal?: boolean }) =>
    apiClient.post<TicketMessage>(`/v1/tickets/${id}/messages`, body),
  attachments: (id: number) =>
    apiClient.get<Page<TicketAttachment> | TicketAttachment[]>(`/v1/tickets/${id}/attachments`),
  createAttachment: (
    id: number,
    body: { file_name: string; file_key: string; file_size: number; content_type?: string; message?: number | null },
  ) => apiClient.post<TicketAttachment>(`/v1/tickets/${id}/attachments`, body),
  events: (id: number) => apiClient.get<Page<TicketEvent>>(`/v1/tickets/${id}/events`),
}

export const TICKET_STATUSES = ['open', 'in_progress', 'resolved', 'closed', 'rejected'] as const
export const TICKET_PRIORITIES = ['low', 'medium', 'high', 'urgent'] as const

export function statusBadgeClass(status: string): string {
  switch (status) {
    case 'resolved':
    case 'succeeded':
    case 'completed':
      return 'badge b-ok'
    case 'closed':
    case 'rejected':
    case 'failed':
      return 'badge b-err'
    case 'in_progress':
    case 'pending':
      return 'badge b-warn'
    case 'open':
      return 'badge b-info'
    default:
      return 'badge b-neu'
  }
}

export function priorityBadgeClass(priority: string): string {
  switch (priority) {
    case 'urgent':
      return 'badge b-err'
    case 'high':
      return 'badge b-warn'
    case 'medium':
      return 'badge b-info'
    default:
      return 'badge b-neu'
  }
}
