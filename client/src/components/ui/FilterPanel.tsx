import type { CandidateListFilters } from '../../features/discovery/types'

export function FilterPanel({ filters, onChange }: { filters: CandidateListFilters; onChange: (f: CandidateListFilters) => void }) {
  return (
    <fieldset>
      <legend>Filters</legend>
      <label>
        City
        <input value={filters.city ?? ''} onChange={(e) => onChange({ ...filters, city: e.target.value || undefined })} />
      </label>
      <label>
        Category
        <input value={filters.category ?? ''} onChange={(e) => onChange({ ...filters, category: e.target.value || undefined })} />
      </label>
      <label>
        Subcategory
        <input value={filters.subcategory ?? ''} onChange={(e) => onChange({ ...filters, subcategory: e.target.value || undefined })} />
      </label>
      <label>
        Experience months
        <input type="number" value={filters.experience_months ?? ''} onChange={(e) => onChange({ ...filters, experience_months: e.target.value ? Number(e.target.value) : undefined })} />
      </label>
    </fieldset>
  )
}