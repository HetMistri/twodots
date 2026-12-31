import { createContext, useCallback, useContext, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { X } from 'lucide-react'

export type ToastFn = (msg: string) => void

interface ToastEntry {
  id: number
  msg: string
}

const ToastContext = createContext<ToastFn | null>(null)

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastEntry[]>([])
  const nextId = useRef(1)

  const dismiss = useCallback((id: number) => {
    setToasts((prev) => prev.filter((t) => t.id !== id))
  }, [])

  const push = useCallback<ToastFn>(
    (msg) => {
      const id = nextId.current++
      setToasts((prev) => [...prev.slice(-2), { id, msg }])
      window.setTimeout(() => dismiss(id), 4000)
    },
    [dismiss],
  )

  return (
    <ToastContext.Provider value={push}>
      {children}
      <div className="toast-stack" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className="toast" role="status">
            <span>{t.msg}</span>
            <button
              type="button"
              className="iconbtn"
              style={{ width: 32, height: 32 }}
              aria-label="Dismiss notification"
              onClick={() => dismiss(t.id)}
            >
              <X className="ic sm" aria-hidden="true" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

/** Returns a function that shows a toast: `const toast = useToast(); toast('Saved')` */
export function useToast(): ToastFn {
  const ctx = useContext(ToastContext)
  if (!ctx) throw new Error('useToast must be used within ToastProvider')
  return ctx
}

export default ToastProvider
