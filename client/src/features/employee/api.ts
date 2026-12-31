import { apiClient } from '../../lib/api/client'
import type {
  CreateEducationBody,
  CreateExperienceBody,
  DashboardData,
  Education,
  EmployeeProfile,
  Experience,
  ProfilePictureResponse,
  UpdateEducationBody,
  UpdateExperienceBody,
  UpdateProfileBody,
  Visibility,
  VisibilityResponse,
} from './types'

/* Experience/education lists are RAW arrays on the backend (no envelope). */
export const employeeApi = {
  profile: () => apiClient.get<EmployeeProfile>('/v1/employees/me/profile'),
  updateProfile: (body: UpdateProfileBody) =>
    apiClient.patch<EmployeeProfile>('/v1/employees/me/profile', body),
  dashboard: () => apiClient.get<DashboardData>('/v1/employees/me/dashboard'),
  setVisibility: (visibility: Visibility) =>
    apiClient.patch<VisibilityResponse>('/v1/employees/me/visibility', { visibility }),
  experience: () => apiClient.get<Experience[]>('/v1/employees/me/experience'),
  createExperience: (body: CreateExperienceBody) =>
    apiClient.post<Experience>('/v1/employees/me/experience', body),
  updateExperience: (id: number, body: UpdateExperienceBody) =>
    apiClient.patch<Experience>(`/v1/employees/me/experience/${id}`, body),
  deleteExperience: (id: number) =>
    apiClient.delete<void>(`/v1/employees/me/experience/${id}`),
  education: () => apiClient.get<Education[]>('/v1/employees/me/education'),
  createEducation: (body: CreateEducationBody) =>
    apiClient.post<Education>('/v1/employees/me/education', body),
  updateEducation: (id: number, body: UpdateEducationBody) =>
    apiClient.patch<Education>(`/v1/employees/me/education/${id}`, body),
  deleteEducation: (id: number) =>
    apiClient.delete<void>(`/v1/employees/me/education/${id}`),
  uploadProfilePicture: (file: File) => {
    const form = new FormData()
    form.append('file', file)
    return apiClient.postForm<ProfilePictureResponse>('/v1/employees/me/profile-picture', form)
  },
  deleteProfilePicture: () =>
    apiClient.delete<void>('/v1/employees/me/profile-picture'),
}
