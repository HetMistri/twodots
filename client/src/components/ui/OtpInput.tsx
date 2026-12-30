import { useRef } from 'react'

export interface OtpInputProps {
  value: string
  onChange: (v: string) => void
  length?: number
  disabled?: boolean
}

export function OtpInput({ value, onChange, length = 6, disabled }: OtpInputProps) {
  const refs = useRef<Array<HTMLInputElement | null>>([])
  const digits = value.split('').concat(Array(length).fill('')).slice(0, length)

  const setDigit = (i: number, d: string) => {
    const next = [...digits]
    next[i] = d
    onChange(next.join(''))
  }

  return (
    <div role="group" aria-label="One-time code" style={{ display: 'flex', gap: 8 }}>
      {digits.map((d, i) => (
        <input
          key={i}
          ref={(el) => { refs.current[i] = el }}
          type="text"
          inputMode="numeric"
          autoComplete={i === 0 ? 'one-time-code' : 'off'}
          maxLength={1}
          value={d}
          disabled={disabled}
          aria-label={`Digit ${i + 1}`}
          onChange={(e) => {
            const v = e.target.value.replace(/\D/g, '').slice(-1)
            setDigit(i, v)
            if (v && i < length - 1) refs.current[i + 1]?.focus()
          }}
          onKeyDown={(e) => {
            if (e.key === 'Backspace' && !digits[i] && i > 0) refs.current[i - 1]?.focus()
            if (e.key === 'ArrowLeft' && i > 0) refs.current[i - 1]?.focus()
            if (e.key === 'ArrowRight' && i < length - 1) refs.current[i + 1]?.focus()
          }}
          onPaste={(e) => {
            e.preventDefault()
            const text = e.clipboardData.getData('text').replace(/\D/g, '').slice(0, length)
            const next = Array(length).fill('')
            text.split('').forEach((c, idx) => { next[idx] = c })
            onChange(next.join(''))
            refs.current[Math.min(text.length, length - 1)]?.focus()
          }}
          style={{ width: 40, height: 48, textAlign: 'center', fontSize: 20 }}
        />
      ))}
    </div>
  )
}