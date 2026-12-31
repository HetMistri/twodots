import { useId } from 'react'
import type { InputHTMLAttributes } from 'react'

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  /**
   * String: renders the shared .bad border + .err text and wires
   * aria-invalid / aria-describedby. `true` (legacy): .bad border only.
   */
  error?: string | boolean
}

export function Input({ error, className, id, 'aria-describedby': describedBy, ...props }: InputProps) {
  const generatedId = useId()
  const inputId = id ?? generatedId
  const errText = typeof error === 'string' && error ? error : undefined
  const hasError = Boolean(error) || props['aria-invalid'] === true || props['aria-invalid'] === 'true'
  const errId = `${inputId}-error`

  const cls = ['inp', hasError ? 'bad' : '', className].filter(Boolean).join(' ')
  const ariaDescribedBy =
    [describedBy, errText ? errId : undefined].filter(Boolean).join(' ') || undefined

  return (
    <>
      <input
        id={inputId}
        className={cls}
        aria-invalid={hasError || undefined}
        aria-describedby={ariaDescribedBy}
        {...props}
      />
      {errText ? (
        <span className="err" id={errId}>
          {errText}
        </span>
      ) : null}
    </>
  )
}

export default Input
