import type { ChangeEvent } from 'react'
import { useRef } from 'react'

export interface FileDropzoneProps {
  accept: string
  maxSize?: number
  onFile: (file: File) => void
  label?: string
}

export function FileDropzone({ accept, maxSize, onFile, label }: FileDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const handleChange = (e: ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0]
    if (f) onFile(f)
  }
  return (
    <div className="file-dropzone">
      <label>{label ?? 'Select a file'}</label>
      <input ref={inputRef} type="file" accept={accept} onChange={handleChange} />
      {maxSize ? <p className="hint">Max size: {Math.round(maxSize / 1024 / 1024)} MB</p> : null}
    </div>
  )
}