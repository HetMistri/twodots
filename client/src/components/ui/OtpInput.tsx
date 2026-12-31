import { useRef } from 'react'

export interface OtpInputProps {
  value: string
  onChange: (v: string) => void
  length?: number
  disabled?: boolean
  id?: string
}

export function OtpInput({ value, onChange, length = 6, disabled, id }: OtpInputProps) {
  const refs = useRef<Array<HTMLInputElement | null>>([])
  const digits = value.padEnd(length, ' ').split('').slice(0, length)

  const setDigit = (i: number, d: string) => {
    const next = value.padEnd(length, ' ').split('').slice(0, length)
    next[i] = d
    onChange(next.join('').trimEnd())
  }

  return (
    <div className="otp-row" role="group" aria-label="One-time code">
      {digits.map((d, i) => (
        <input
          key={i}
          ref={(el) => { refs.current[i] = el }}
          id={i === 0 ? id : undefined}
          className="otp-cell"
          type="text"
          inputMode="numeric"
          autoComplete={i === 0 ? 'one-time-code' : 'off'}
          maxLength={1}
          value={d === ' ' ? '' : d}
          disabled={disabled}
          aria-label={`Digit ${i + 1}`}
          onChange={(e) => {
            const pasted = e.target.value.replace(/\D/g, '')
            if (pasted.length > 1) {
              const text = pasted.slice(0, length - i)
              const next = value.padEnd(length, ' ').split('').slice(0, length)
              text.split('').forEach((c, idx) => { next[i + idx] = c })
              onChange(next.join('').trimEnd())
              refs.current[Math.min(i + text.length, length - 1)]?.focus()
              return
            }
            const v = pasted.slice(-1)
            setDigit(i, v)
            if (v && i < length - 1) refs.current[i + 1]?.focus()
          }}
          onKeyDown={(e) => {
            const current = value[i] ?? ''
            if (e.key === 'Backspace' && !current && i > 0) refs.current[i - 1]?.focus()
            if (e.key === 'ArrowLeft' && i > 0) refs.current[i - 1]?.focus()
            if (e.key === 'ArrowRight' && i < length - 1) refs.current[i + 1]?.focus()
          }}
          onPaste={(e) => {
            e.preventDefault()
            const text = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, length)
            const next = Array(length).fill(' ')
            text.split('').forEach((c, idx) => { next[idx] = c })
            onChange(next.join('').trimEnd())
            refs.current[Math.min(text.length, length - 1)]?.focus()
          }}
        />
      ))}
    </div>
  )
}
