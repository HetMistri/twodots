import { apiClient } from '../../lib/api/client'
import type {
  ConfirmProfileBody,
  ConfirmProfileResponse,
  ConfirmUploadBody,
  CvDownloadResponse,
  CvExtraction,
  EmployeeCV,
  GenerateCvResponse,
  PatchExtractionBody,
  UploadIntent,
  UploadIntentBody,
} from './types'

export const cvApi = {
  uploadIntent: (body: UploadIntentBody) =>
    apiClient.post<UploadIntent>('/v1/employees/me/cv/upload-intent', body),
  confirmUpload: (body: ConfirmUploadBody) =>
    apiClient.post<EmployeeCV>('/v1/employees/me/cv/confirm-upload', body),
  /** RAW LIST (desc by version), no pagination envelope. */
  list: () => apiClient.get<EmployeeCV[]>('/v1/employees/me/cv'),
  extraction: () => apiClient.get<CvExtraction>('/v1/employees/me/cv/extraction'),
  patchExtraction: (body: PatchExtractionBody) =>
    apiClient.patch<CvExtraction>('/v1/employees/me/cv/extraction', body),
  confirmProfile: (body: ConfirmProfileBody = {}) =>
    apiClient.post<ConfirmProfileResponse>('/v1/employees/me/profile/confirm', body),
  generate: () => apiClient.post<GenerateCvResponse>('/v1/employees/me/cv/generate'),
  download: (id: number) =>
    apiClient.post<CvDownloadResponse>(`/v1/employees/me/cv/${id}/download`),
}
