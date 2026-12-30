import { Input } from './Input'

export function SearchBar({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  return <Input value={value} onChange={(e) => onChange(e.target.value)} placeholder="Search candidates" />
}