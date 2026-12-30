export interface Category { id: string; name: string; description?: string; is_active?: boolean }
export interface Subcategory { id: string; category_id: string; name: string; is_active?: boolean }
export interface Skill { id: string; name: string; category_id?: string; is_active?: boolean }
export interface ListResponse<T> { items: T[]; count?: number; next?: string | null; previous?: string | null }