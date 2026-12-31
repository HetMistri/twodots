import { Search } from 'lucide-react'

export interface SearchBarProps {
  value: string
  onChange: (v: string) => void
  placeholder?: string
}

export function SearchBar({ value, onChange, placeholder }: SearchBarProps) {
  const ph = placeholder ?? 'Search candidates'
  return (
    <div className="search">
      <Search className="ic sm" aria-hidden="true" />
      <input
        type="search"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={ph}
        aria-label={ph}
      />
    </div>
  )
}
