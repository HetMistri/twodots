export function FilterChip({ label, onRemove }: { label: string; onRemove: () => void }) {
  return (
    <button type="button" className="filter-chip" onClick={onRemove} aria-label={`Remove ${label}`}>
      {label} ×
    </button>
  )
}