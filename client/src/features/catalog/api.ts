import { apiClient } from '../../lib/api/client'
import type { Category, Subcategory, Skill, ListResponse } from './types'

export const catalogApi = {
  categories: () => apiClient.get<ListResponse<Category> | Category[]>('/v1/catalog/categories'),
  subcategories: () => apiClient.get<ListResponse<Subcategory> | Subcategory[]>('/v1/catalog/subcategories'),
  skills: () => apiClient.get<ListResponse<Skill> | Skill[]>('/v1/catalog/skills'),
  createCategory: (body: Partial<Category>) => apiClient.post<Category>('/v1/admin/categories', body),
  updateCategory: (id: string, body: Partial<Category>) => apiClient.put<Category>(`/v1/admin/categories/${id}`, body),
  deleteCategory: (id: string) => apiClient.delete<void>(`/v1/admin/categories/${id}`),
  createSkill: (body: Partial<Skill>) => apiClient.post<Skill>('/v1/admin/skills', body),
  updateSkill: (id: string, body: Partial<Skill>) => apiClient.put<Skill>(`/v1/admin/skills/${id}`, body),
  deleteSkill: (id: string) => apiClient.delete<void>(`/v1/admin/skills/${id}`),
}