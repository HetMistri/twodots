import { apiClient } from '../../lib/api/client'
import type { Page } from '../../lib/api/pagination'
import type {
  CatalogListParams,
  Category,
  CreateCategoryBody,
  CreateSkillBody,
  CreateSubcategoryBody,
  Skill,
  Subcategory,
  UpdateCategoryBody,
  UpdateSkillBody,
  UpdateSubcategoryBody,
} from './types'

function qs(params?: CatalogListParams): string {
  if (!params) return ''
  const search = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') search.set(k, String(v))
  })
  const s = search.toString()
  return s ? `?${s}` : ''
}

/* Reads need manage_categories permission contexts server-side; writes are
 * POST/PATCH only. DELETE returns 405 on the backend, so no delete methods. */
export const catalogApi = {
  categories: (params?: CatalogListParams) =>
    apiClient.get<Page<Category>>(`/v1/catalog/categories${qs(params)}`),
  createCategory: (body: CreateCategoryBody) =>
    apiClient.post<Category>('/v1/catalog/categories', body),
  updateCategory: (id: number, body: UpdateCategoryBody) =>
    apiClient.patch<Category>(`/v1/catalog/categories/${id}`, body),
  subcategories: (params?: CatalogListParams) =>
    apiClient.get<Page<Subcategory>>(`/v1/catalog/subcategories${qs(params)}`),
  createSubcategory: (body: CreateSubcategoryBody) =>
    apiClient.post<Subcategory>('/v1/catalog/subcategories', body),
  updateSubcategory: (id: number, body: UpdateSubcategoryBody) =>
    apiClient.patch<Subcategory>(`/v1/catalog/subcategories/${id}`, body),
  skills: (params?: CatalogListParams) =>
    apiClient.get<Page<Skill>>(`/v1/catalog/skills${qs(params)}`),
  createSkill: (body: CreateSkillBody) =>
    apiClient.post<Skill>('/v1/catalog/skills', body),
  updateSkill: (id: number, body: UpdateSkillBody) =>
    apiClient.patch<Skill>(`/v1/catalog/skills/${id}`, body),
}
