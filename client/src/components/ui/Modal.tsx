import { useEffect, useId, useRef } from 'react'
import type { ReactNode } from 'react'
import { X } from 'lucide-react'

export interface ModalProps {
  open: boolean
  onClose: () => void
  title?: ReactNode
  /** Accessible name when no `title` is rendered. */
  ariaLabel?: string
  wide?: boolean
  children: ReactNode
}

const FOCUSABLE =
  'a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'

/**
 * Generic focus-trapped dialog on the shared .modal/.box (+ .scrim).
 * Escape and scrim-click close; focus moves to the first focusable element
 * on open and returns to the previously focused element on close.
 * No close (X) button is rendered — callers provide their own actions.
 */
export function Modal({ open, onClose, title, ariaLabel, wide, children }: ModalProps) {
  const boxRef = useRef<HTMLDivElement>(null)
  const titleId = useId()

  useEffect(() => {
    if (!open) return
    const previouslyFocused = document.activeElement as HTMLElement | null
    const box = boxRef.current
    const first = box?.querySelector<HTMLElement>(FOCUSABLE)
    first?.focus()

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault()
        onClose()
        return
      }
      if (e.key !== 'Tab' || !box) return
      const focusables = Array.from(box.querySelectorAll<HTMLElement>(FOCUSABLE))
      if (focusables.length === 0) return
      const firstEl = focusables[0]
      const lastEl = focusables[focusables.length - 1]
      if (e.shiftKey && document.activeElement === firstEl) {
        e.preventDefault()
        lastEl.focus()
      } else if (!e.shiftKey && document.activeElement === lastEl) {
        e.preventDefault()
        firstEl.focus()
      }
    }

    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('keydown', onKeyDown)
      previouslyFocused?.focus?.()
    }
  }, [open, onClose])

  if (!open) return null

  return (
    <div className="modal">
      <div className="scrim" aria-hidden="true" onClick={onClose} />
      <div
        ref={boxRef}
        className={`box${wide ? ' wide' : ''}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby={title ? titleId : undefined}
        aria-label={title ? undefined : ariaLabel}
      >
        {title ? (
          <div className="spread" style={{ marginBottom: 14 }}>
            <h2 id={titleId}>{title}</h2>
            <button type="button" className="iconbtn" aria-label="Close dialog" onClick={onClose}>
              <X className="ic" aria-hidden="true" />
            </button>
          </div>
        ) : null}
        {children}
      </div>
    </div>
  )
}

export default Modal
