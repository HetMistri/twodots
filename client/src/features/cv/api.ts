import { apiClient } from '../../lib/api/client'
import type { UploadIntent, ExtractionStatus, CvVersion, GenerationStatus } from './types'

export const cvApi = {
  uploadIntent: (body: { filename: string; contentType: string; size: number }) =>
    apiClient.post<UploadIntent>('/v1/employees/me/cv/upload-intent', body),
  confirmUpload: (body: { file_ref: string }) => apiClient.post('/v1/employees/me/cv/confirm-upload', body),
  extraction: () => apiClient.get<ExtractionStatus>('/v1/employees/me/cv/extraction'),
  confirmProfile: (body: Record<string, unknown>) => apiClient.post('/v1/employees/me/profile/confirm', body),
  list: () => apiClient.get<CvVersion[]>('/v1/employees/me/cv'),
  download: (id: string) => apiClient.get<{ url: string }>(`/v1/employees/me/cv/${id}/download`),
  generate: () => apiClient.post('/v1/employees/me/cv/generate'),
  generationStatus: () => apiClient.get<GenerationStatus>('/v1/employees/me/cv/generation-status'),
}