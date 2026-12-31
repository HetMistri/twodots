export interface UploadProgressProps {
  value?: number
  indeterminate?: boolean
}

export function UploadProgress({ value, indeterminate }: UploadProgressProps) {
  const pct = indeterminate ? 100 : Math.min(100, Math.max(0, value ?? 0))
  return (
    <div
      className="prog"
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={indeterminate ? undefined : pct}
      aria-label="Upload progress"
    >
      <i style={{ width: `${pct}%` }} />
    </div>
  )
}
