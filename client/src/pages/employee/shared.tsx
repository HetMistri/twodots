import type { ReactNode } from 'react'
import type { Page } from '../../lib/api/pagination'

/* Verified against server/apps/employees/models.py EmployeeProfile.JobStatus. */
export const JOB_STATUSES = [
  { value: 'looking', label: 'Looking' },
  { value: 'open_to_better', label: 'Open to better opportunities' },
  { value: 'not_looking', label: 'Not looking' },
] as const

export type JobStatusValue = (typeof JOB_STATUSES)[number]['value']

export function jobStatusLabel(value: string | null | undefined): string {
  const found = JOB_STATUSES.find((s) => s.value === value)
  return found ? found.label : humanize(value)
}

export function humanize(value: string | null | undefined): string {
  if (!value) return '—'
  const text = value.replace(/_/g, ' ').trim()
  return text.charAt(0).toUpperCase() + text.slice(1)
}

export function statusBadgeClass(status: string | null | undefined): string {
  switch ((status ?? '').toLowerCase()) {
    case 'ready':
    case 'extracted':
    case 'confirmed':
    case 'complete':
    case 'completed':
    case 'succeeded':
    case 'resolved':
      return 'badge b-ok'
    case 'failed':
    case 'closed':
    case 'rejected':
      return 'badge b-err'
    case 'queued':
    case 'processing':
    case 'generating':
    case 'in_progress':
    case 'pending':
    case 'draft':
      return 'badge b-warn'
    case 'open':
      return 'badge b-info'
    default:
      return 'badge b-neu'
  }
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return '—'
  return new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' }).format(d)
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return '—'
  return new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium' }).format(d)
}

/* Fetch every page (bounded) from a paginated catalog endpoint. */
export async function fetchAllPages<T>(
  fetchPage: (page: number) => Promise<Page<T>>,
): Promise<T[]> {
  const out: T[] = []
  let page = 1
  while (page <= 20) {
    const result = await fetchPage(page)
    out.push(...result.results)
    if (!result.next) break
    page += 1
  }
  return out
}

export function PageHead({
  title,
  sub,
  acts,
}: {
  title: string
  sub?: string
  acts?: ReactNode
}) {
  return (
    <div className="pagehead">
      <div>
        <h1>{title}</h1>
        {sub ? <p className="sub">{sub}</p> : null}
      </div>
      {acts ? <div className="acts">{acts}</div> : null}
    </div>
  )
}

export function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms))
}
