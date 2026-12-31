import { useEffect } from 'react'
import type { ReactNode } from 'react'

export function CheckoutFocusMode({ children }: { children: ReactNode }) {
  useEffect(() => {
    document.body.classList.add('focusmode')
    return () => {
      document.body.classList.remove('focusmode')
    }
  }, [])

  return <div className="focusmode">{children}</div>
}
