import type { Page } from '../../lib/api/pagination'

export interface Subcategory {
  id: number
  name: string
  slug: string
  category: number
  is_active: boolean
}

export interface Category {
  id: number
  name: string
  slug: string
  is_active: boolean
  subcategories: Subcategory[]
}

export interface Skill {
  id: number
  name: string
  slug: string
  is_active: boolean
}

export interface CreateCategoryBody {
  name: string
  slug: string
  is_active?: boolean
}
export type UpdateCategoryBody = Partial<CreateCategoryBody>

export interface CreateSubcategoryBody {
  name: string
  slug: string
  category: number
  is_active?: boolean
}
export type UpdateSubcategoryBody = Partial<CreateSubcategoryBody>

export interface CreateSkillBody {
  name: string
  slug: string
  is_active?: boolean
}
export type UpdateSkillBody = Partial<CreateSkillBody>

export interface CatalogListParams {
  is_active?: boolean | string
  page?: number
  page_size?: number
}

export type ListResponse<T> = Page<T>
