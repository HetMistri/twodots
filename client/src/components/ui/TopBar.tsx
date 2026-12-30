import type { ReactNode } from 'react'

export interface TopBarProps {
  title?: string
  children?: ReactNode
}

export function TopBar({ title, children }: TopBarProps) {
  return (
    <header className="top-bar">
      {title ? <h1>{title}</h1> : null}
      {children}
    </header>
  )
}

export default TopBar
