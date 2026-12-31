import type { ReactNode } from 'react'
import { Inbox } from 'lucide-react'
import { Button } from './Button'

export function LoadingState({ label }: { label?: string }) {
  return (
    <div role="status" aria-busy="true" aria-label={label ?? 'Loading'}>
      <div className="skel" style={{ height: 28, width: '45%', marginBottom: 12 }} />
      <div className="skel" style={{ height: 110, marginBottom: 12 }} />
      <div className="skel" style={{ height: 110, marginBottom: 12 }} />
      <div className="skel" style={{ height: 110 }} />
      <span className="sr">{label ?? 'Loading…'}</span>
    </div>
  )
}

export interface ErrorStateProps {
  title?: string
  message?: string
  onRetry?: () => void
}

export function ErrorState({ title, message, onRetry }: ErrorStateProps) {
  return (
    <div className="alert a-err" role="alert">
      <div>
        {title ? <p style={{ marginBottom: 4 }}><b>{title}</b></p> : null}
        <p>{message ?? 'Something went wrong. Please try again.'}</p>
        {onRetry ? (
          <p style={{ marginTop: 10 }}>
            <Button variant="secondary" size="sm" onClick={onRetry}>
              Try again
            </Button>
          </p>
        ) : null}
      </div>
    </div>
  )
}

export interface EmptyStateProps {
  title?: string
  message?: string
  icon?: ReactNode
  actionLabel?: string
  onAction?: () => void
}

export function EmptyState({ title, message, icon, actionLabel, onAction }: EmptyStateProps) {
  return (
    <div className="empty">
      <div className="eic" aria-hidden="true">
        {icon ?? <Inbox className="ic lg" aria-hidden="true" />}
      </div>
      <p><b>{title ?? 'Nothing here yet'}</b></p>
      {message ? <p className="mut small" style={{ marginTop: 4 }}>{message}</p> : null}
      {actionLabel && onAction ? (
        <p style={{ marginTop: 14 }}>
          <Button size="sm" onClick={onAction}>
            {actionLabel}
          </Button>
        </p>
      ) : null}
    </div>
  )
}
