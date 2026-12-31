import type { ReactNode } from 'react'
import { Menu } from 'lucide-react'

export interface TopBarProps {
  title?: string
  children?: ReactNode
  /** Renders the mobile hamburger (.mobnav) that toggles the side drawer. */
  onMenuClick?: () => void
  menuExpanded?: boolean
  menuControls?: string
}

export function TopBar({ title, children, onMenuClick, menuExpanded, menuControls }: TopBarProps) {
  return (
    <header className="top">
      {onMenuClick ? (
        <button
          type="button"
          className="iconbtn mobnav"
          aria-label="Toggle navigation"
          aria-expanded={menuExpanded}
          aria-controls={menuControls}
          onClick={onMenuClick}
        >
          <Menu className="ic" aria-hidden="true" />
        </button>
      ) : null}
      {title ? <span className="ttl">{title}</span> : null}
      {children}
    </header>
  )
}

export default TopBar
