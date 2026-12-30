export type UploadStatusState = 'queued' | 'processing' | 'failed' | 'manual-entry' | 'ready'

export function UploadStatus({ status, message }: { status: UploadStatusState; message?: string }) {
  const text = message ?? status
  return <p className="upload-status" data-status={status}>{text}</p>
}