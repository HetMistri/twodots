import { apiClient } from '../../lib/api/client'
import type { EmployeeProfile, DashboardData, Experience, Education } from './types'

export const employeeApi = {
  profile: () => apiClient.get<EmployeeProfile>('/v1/employees/me/profile'),
  updateProfile: (body: Partial<EmployeeProfile>) => apiClient.patch<EmployeeProfile>('/v1/employees/me/profile', body),
  dashboard: () => apiClient.get<DashboardData>('/v1/employees/me/dashboard'),
  visibility: (body: { visibility?: boolean; available?: boolean }) => apiClient.patch('/v1/employees/me/visibility', body),
  experience: () => apiClient.get<Experience[]>('/v1/employees/me/experience'),
  addExperience: (body: Omit<Experience, 'id'>) => apiClient.post<Experience>('/v1/employees/me/experience', body),
  education: () => apiClient.get<Education[]>('/v1/employees/me/education'),
  addEducation: (body: Omit<Education, 'id'>) => apiClient.post<Education>('/v1/employees/me/education', body),
  exportCsv: () => apiClient.post('/v1/auth/me/export-csv'),
  deletionRequest: () => apiClient.post('/v1/auth/me/deletion-request'),
  cancelDeletion: () => apiClient.post('/v1/auth/me/deletion-request/cancel'),
}