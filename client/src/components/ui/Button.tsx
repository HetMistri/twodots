import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { Loader2 } from 'lucide-react'

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger'
  size?: 'sm'
  loading?: boolean
  children: ReactNode
}

const VARIANT_CLASS: Record<NonNullable<ButtonProps['variant']>, string> = {
  primary: 'pri',
  secondary: 'sec',
  ghost: 'ghost',
  danger: 'dng',
}

export function Button({
  variant = 'primary',
  size,
  loading,
  type = 'button',
  className,
  disabled,
  children,
  ...rest
}: ButtonProps) {
  const cls = [
    'btn',
    VARIANT_CLASS[variant],
    size === 'sm' ? 'sm' : '',
    className,
  ]
    .filter(Boolean)
    .join(' ')
  return (
    <button
      type={type}
      className={cls}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...rest}
    >
      {loading ? <Loader2 className="ic sm spin" aria-hidden="true" /> : null}
      {children}
    </button>
  )
}

export default Button
