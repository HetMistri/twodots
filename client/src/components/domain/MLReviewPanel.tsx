import { useState } from 'react'

export interface MLReviewPanelProps {
  fields: Record<string, unknown>
  suggestedCategory?: string
  onConfirm: (fields: Record<string, unknown>) => void
}

export function MLReviewPanel({ fields, suggestedCategory, onConfirm }: MLReviewPanelProps) {
  const [draft, setDraft] = useState<Record<string, unknown>>(fields)
  return (
    <div className="ml-review-panel">
      <p className="hint">Suggested category (suggestion): {suggestedCategory ?? '—'}</p>
      {Object.keys(draft).map((k) => (
        <div key={k}>
          <label>{k}</label>
          <input
            value={String(draft[k] ?? '')}
            onChange={(e) => setDraft((d) => ({ ...d, [k]: e.target.value }))}
          />
        </div>
      ))}
      <button type="button" onClick={() => onConfirm(draft)}>Confirm</button>
    </div>
  )
}