export function EntitlementBadge({ entitled }: { entitled: boolean }) {
  return (
    <span role="status" aria-label={entitled ? 'Access purchased' : 'Locked'}>
      {entitled ? '✓ Access purchased' : '🔒 Locked'}
    </span>
  )
}