export interface UploadIntent {
  presigned_url: string
  file_ref: string
  server_limit: number
}

export interface ExtractionStatus {
  status: 'queued' | 'processing' | 'ready' | 'failed'
  fields?: Record<string, unknown>
  suggested_category?: string
}

export interface CvVersion {
  id: string
  filename?: string
  created_at: string
  status?: string
}

export interface GenerationStatus {
  status: string
  url?: string
}