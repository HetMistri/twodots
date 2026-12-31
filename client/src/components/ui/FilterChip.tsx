import { X } from 'lucide-react'

export function FilterChip({ label, onRemove }: { label: string; onRemove: () => void }) {
  return (
    <span className="chip neu">
      {label}
      <button type="button" onClick={onRemove} aria-label={`Remove ${label}`}>
        <X className="ic sm" aria-hidden="true" />
      </button>
    </span>
  )
}
