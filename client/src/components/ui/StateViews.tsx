export function LoadingState() {
  return <div className="state-loading">Loading…</div>
}
export function EmptyState() {
  return <div className="state-empty">Nothing here</div>
}
export function ErrorState({ message }: { message?: string }) {
  return <div className="state-error">{message ?? 'Something went wrong'}</div>
}