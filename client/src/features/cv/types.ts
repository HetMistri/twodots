import type { EmployeeProfile } from '../employee/types'

export interface UploadIntentBody {
  filename: string
  content_type: string
  size_bytes: number
}

/** S3 presigned POST: upload FormData fields to `url` directly. */
export interface UploadIntent {
  intent_id: string
  url: string
  fields: Record<string, string>
}

export interface ConfirmUploadBody {
  intent_id: string
}

export interface EmployeeCV {
  id: number
  version: number
  original_filename: string
  mime_type: string
  size_bytes: number
  is_current: boolean
  extraction_status: string
  uploaded_at: string
  kind: 'uploaded' | 'generated'
  generation_status: string
  template_name: string | null
  template_version: string | null
  generated_at: string | null
  profile_version: number
  source_deleted_at: string | null
  error_code: string | null
}

/** Back-compat alias for pages importing CvVersion. */
export type CvVersion = EmployeeCV

export interface ExtractedSkill {
  name: string
  skill_id: number | null
  in_catalog: boolean
}

/** Verified in employees/views.py _extraction_payload (~L398-420). */
export interface CvExtraction {
  extracted_fields: Record<string, unknown>
  suggested_category: number | null
  confidence: number | null
  ml_model_version: string | null
  primary_category: number | null
  primary_category_name: string | null
  sub_category_name: string | null
  skills: ExtractedSkill[]
}

export type ExtractionStatus = CvExtraction

export interface PatchExtractionBody {
  extracted_fields?: Record<string, unknown>
  suggested_category?: number | null
}

export interface ConfirmProfileBody {
  category_id?: number | null
}

export type ConfirmProfileResponse = EmployeeProfile

export interface GenerateCvResponse {
  profile_version: number
  generation_status: string
}

export interface CvDownloadResponse {
  download_url: string
  cv_version: number
  expires_in: number
}
