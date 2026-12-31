import type { FilterCandidateList } from '../../lib/types'

export interface FilterPanelProps {
  /** Current filter values (controlled). */
  filters: FilterCandidateList
  onChange: (f: FilterCandidateList) => void
  /** Adds the mobile-drawer .open transform class. */
  open?: boolean
}

export function FilterPanel({ filters, onChange, open }: FilterPanelProps) {
  return (
    <div className={`filters${open ? ' open' : ''}`}>
      <fieldset>
        <legend>Filters</legend>
        <label>
          City
          <input className="inp" value={filters.city ?? ''} onChange={(e) => onChange({ ...filters, city: e.target.value || undefined })} />
        </label>
        <label>
          Category
          <input className="inp" value={filters.category ?? ''} onChange={(e) => onChange({ ...filters, category: e.target.value || undefined })} />
        </label>
        <label>
          Subcategory
          <input className="inp" value={filters.subcategory ?? ''} onChange={(e) => onChange({ ...filters, subcategory: e.target.value || undefined })} />
        </label>
        <label>
          Experience months
          <input className="inp" type="number" value={filters.experience_months ?? ''} onChange={(e) => onChange({ ...filters, experience_months: e.target.value ? Number(e.target.value) : undefined })} />
        </label>
      </fieldset>
    </div>
  )
}
