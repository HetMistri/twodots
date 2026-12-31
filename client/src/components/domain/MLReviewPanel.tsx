import { useEffect, useState } from 'react'
import { Button } from '../ui/Button'

export interface MLExtractionLike {
  fields?: Record<string, unknown>
  suggested_category?: string | null
  suggestedCategory?: string | null
}

export interface MLReviewPanelProps {
  /** Frozen shape: the extraction object (fields + suggested category). */
  extraction?: MLExtractionLike | null
  /** Legacy shape: extracted fields record. */
  fields?: Record<string, unknown>
  /** Legacy shape: ML-suggested category label. */
  suggestedCategory?: string | null
  /** Optional extracted skills, rendered as chips above the form. */
  skills?: string[]
  /** Optional selectable categories, rendered as chips (suggested one highlighted). */
  categories?: Array<string | { id?: string | number; name?: string; label?: string }>
  confirmLabel?: string
  disabled?: boolean
  onChange?: (fields: Record<string, unknown>) => void
  onConfirm?: (fields: Record<string, unknown>) => void | Promise<void>
}

function isConfidenceKey(key: string): boolean {
  return /confidence/i.test(key)
}

function scalarInputId(key: string): string {
  return `ml-review-${key.replace(/[^A-Za-z0-9_-]/g, '-')}`
}

/**
 * Presentational ML review panel. Renders editable inputs for scalar
 * extracted fields (non-scalar values are shown read-only), the suggested
 * category, and optional skill/category chips. Confidence scores are never
 * rendered. The parent owns persistence via onConfirm/onChange.
 */
export function MLReviewPanel({
  extraction,
  fields,
  suggestedCategory,
  skills,
  categories,
  confirmLabel = 'Confirm',
  disabled,
  onChange,
  onConfirm,
}: MLReviewPanelProps) {
  const sourceFields = fields ?? extraction?.fields ?? {}
  const suggested = suggestedCategory ?? extraction?.suggested_category ?? extraction?.suggestedCategory ?? null
  // Stable identity for external field changes (new extraction payloads).
  const sourceKey = JSON.stringify(sourceFields)

  const [draft, setDraft] = useState<Record<string, unknown>>(sourceFields)

  useEffect(() => {
    setDraft(JSON.parse(sourceKey) as Record<string, unknown>)
  }, [sourceKey])

  const update = (key: string, value: unknown) => {
    setDraft((d) => {
      const next = { ...d, [key]: value }
      onChange?.(next)
      return next
    })
  }

  const editableKeys = Object.keys(draft).filter((k) => !isConfidenceKey(k))
  const categoryLabels = (categories ?? []).map((cat) =>
    typeof cat === 'string' ? cat : (cat.label ?? cat.name ?? String(cat.id ?? '')),
  )

  return (
    <div className="card">
      <div className="hd">
        <div>
          <h3>Review extracted details</h3>
          <p className="sub">Check everything below, correct anything that is wrong, then confirm.</p>
        </div>
      </div>

      <p className="hint" style={{ marginBottom: 12 }}>
        Suggested category (suggestion): <b>{suggested ?? '—'}</b>
      </p>

      {skills && skills.length > 0 ? (
        <div className="row" style={{ gap: 6, marginBottom: 12 }} aria-label="Extracted skills">
          {skills.map((s) => (
            <span key={s} className="chip neu">
              {s}
            </span>
          ))}
        </div>
      ) : null}

      {categoryLabels.length > 0 ? (
        <div className="row" style={{ gap: 6, marginBottom: 12 }} aria-label="Suggested categories">
          {categoryLabels.map((label) => (
            <span key={label} className={label === suggested ? 'chip' : 'chip neu'}>
              {label}
            </span>
          ))}
        </div>
      ) : null}

      {editableKeys.map((k) => {
        const value = draft[k]
        const id = scalarInputId(k)
        if (typeof value === 'boolean') {
          return (
            <div className="field" key={k}>
              <label className="chk" htmlFor={id}>
                <input
                  id={id}
                  type="checkbox"
                  checked={value}
                  disabled={disabled}
                  onChange={(e) => update(k, e.target.checked)}
                />
                <span>{k}</span>
              </label>
            </div>
          )
        }
        if (value === null || typeof value === 'string' || typeof value === 'number') {
          return (
            <div className="field" key={k}>
              <label htmlFor={id}>{k}</label>
              <input
                id={id}
                className="inp"
                type={typeof value === 'number' ? 'number' : 'text'}
                value={value ?? ''}
                disabled={disabled}
                onChange={(e) =>
                  update(k, typeof value === 'number' && e.target.value !== '' ? Number(e.target.value) : e.target.value || null)
                }
              />
            </div>
          )
        }
        return (
          <div className="field" key={k}>
            <label htmlFor={id}>{k}</label>
            <p className="mut small" id={id}>
              {Array.isArray(value) ? value.map(String).join(', ') : JSON.stringify(value)}
            </p>
          </div>
        )
      })}

      {onConfirm ? (
        <Button
          onClick={() => {
            void onConfirm(draft)
          }}
          disabled={disabled}
        >
          {confirmLabel}
        </Button>
      ) : null}
    </div>
  )
}
