export interface UploadProgressProps {
  value?: number
  indeterminate?: boolean
}

export function UploadProgress({ value, indeterminate }: UploadProgressProps) {
  return (
    <div className="upload-progress">
      <div className="upload-progress-bar" style={{ width: indeterminate ? '100%' : `${value ?? 0}%` }} />
    </div>
  )
}