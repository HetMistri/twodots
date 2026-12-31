import type { ManualPage, Page } from '../../lib/api/pagination'

/* Platform settings bounds (core/models.py, core/serializers.py):
 * cv/ticket sizes are integers 1 MB .. 20 MB inclusive; allowed_cv_types
 * is a non-empty list of non-empty strings; ticket_sla_note <= 300 chars. */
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

export type UpdateSettingsBody = Partial<
  Pick<
    PlatformSettings,
    | 'cv_max_size_bytes'
    | 'ticket_attachment_max_size_bytes'
    | 'allowed_cv_types'
    | 'support_email'
    | 'ticket_attachments_enabled'
    | 'ticket_sla_note'
  >
>

export interface SettingsUpdateResponse {
  settings: PlatformSettings
  revision: number
}

export interface SettingRevision {
  revision: number
  values: Record<string, unknown>
  changed_keys: string[]
  changed_by: number | null
  change_reason: string
  changed_at: string
}

export interface AdminUserListItem {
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

/** Detail flattens profile fields alongside group/permission assignments. */
export interface AdminUserDetail extends AdminUserListItem {
  group_ids: number[]
  direct_permission_ids: number[]
  available_permissions: AvailablePermission[]
  [key: string]: unknown
}

export interface Group {
  id: number
  name: string
  /** Bare codenames on group payloads. */
  codenames: string[]
}

export interface CreateGroupBody {
  name: string
  codenames?: string[]
}
export type UpdateGroupBody = Partial<CreateGroupBody>

export interface SubadminUser {
  id: number
  email: string
  full_name: string
  is_active: boolean
  group_ids: number[]
  /** Prefixed ("app.codename") on subadmin payloads; normalize via can.ts. */
  codenames: string[]
}

export interface CreateSubadminBody {
  email: string
  full_name: string
  password?: string
  group_ids?: number[]
}

export interface UpdateSubadminBody {
  is_active?: boolean
  group_ids?: number[]
}

export interface InviteSubadminBody {
  email: string
  full_name: string
}

export interface AuditLog {
  id: number
  action_code: string
  actor_id: number | null
  target_type: string
  target_id: number | null
  metadata: Record<string, unknown>
  created_at: string
}

export type AuditLogPage = ManualPage<AuditLog>

export interface DashboardCounts {
  employees: number
  employers: number
  orders: number
  payments: number
  refunds: number
  entitlements: number
}

export interface RecentActivity {
  type: string
  id: number
  status: string
  amount_paise: number
  created_at: string
}

export interface AdminDashboardSummary {
  generated_at: string
  counts: DashboardCounts
  order_status_counts: Record<string, number>
  payment_status_counts: Record<string, number>
  refund_status_counts: Record<string, number>
  refunded_amount_paise: number
  recent_activity: RecentActivity[]
}

export type { ManualPage, Page }
