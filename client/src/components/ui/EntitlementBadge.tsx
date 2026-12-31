export interface EntitlementBadgeProps {
  /** Legacy boolean form: true -> Access purchased, false -> Locked. */
  entitled?: boolean
  /** Status string, e.g. 'active' | 'purchased' | 'expired' | 'locked'. */
  status?: string
  /** Explicit display text; wins over status/entitled text. */
  label?: string
}

const OK_STATUSES = new Set(['active', 'granted', 'purchased', 'entitled', 'unlocked', 'ok'])
const WARN_STATUSES = new Set(['locked', 'pending', 'processing', 'none'])

/** Canonical entitlement badge (shared .badge b-ok/b-warn/b-neu with dot). */
export function EntitlementBadge({ entitled, status, label }: EntitlementBadgeProps) {
  let cls = 'badge b-neu'
  let text = label

  if (status) {
    const s = status.toLowerCase()
    if (OK_STATUSES.has(s)) {
      cls = 'badge b-ok'
      text = text ?? 'Access purchased'
    } else if (WARN_STATUSES.has(s)) {
      cls = 'badge b-warn'
      text = text ?? 'Locked'
    } else {
      text = text ?? status
    }
  } else if (typeof entitled === 'boolean') {
    cls = entitled ? 'badge b-ok' : 'badge b-warn'
    text = text ?? (entitled ? 'Access purchased' : 'Locked')
  }

  text = text ?? 'Locked'

  return (
    <span className={cls} role="status" aria-label={text}>
      <span className="cdot" aria-hidden="true" />
      {text}
    </span>
  )
}
