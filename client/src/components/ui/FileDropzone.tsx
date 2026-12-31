import type { ChangeEvent, DragEvent, KeyboardEvent } from 'react'
import { useRef, useState } from 'react'
import { Upload } from 'lucide-react'

export interface FileDropzoneProps {
  accept?: string
  maxSize?: number
  onFile: (file: File) => void
  label?: string
  hint?: string
  disabled?: boolean
}

export function FileDropzone({ accept, maxSize, onFile, label, hint, disabled }: FileDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [hot, setHot] = useState(false)

  const openPicker = () => {
    if (!disabled) inputRef.current?.click()
  }

  const handleChange = (e: ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0]
    if (f) onFile(f)
    e.target.value = ''
  }

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault()
    setHot(false)
    if (disabled) return
    const f = e.dataTransfer.files?.[0]
    if (f) onFile(f)
  }

  const handleKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    if (disabled) return
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      openPicker()
    }
  }

  const hintText =
    hint ?? (maxSize ? `Max size: ${Math.round(maxSize / 1024 / 1024)} MB` : undefined)

  return (
    <div
      className={`drop${hot ? ' hot' : ''}`}
      role="button"
      tabIndex={disabled ? -1 : 0}
      aria-disabled={disabled || undefined}
      aria-label={label ?? 'Upload a file'}
      onClick={openPicker}
      onKeyDown={handleKeyDown}
      onDragEnter={(e) => {
        e.preventDefault()
        if (!disabled) setHot(true)
      }}
      onDragOver={(e) => {
        e.preventDefault()
        e.dataTransfer.dropEffect = disabled ? 'none' : 'copy'
        if (!disabled) setHot(true)
      }}
      onDragLeave={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setHot(false)
      }}
      onDrop={handleDrop}
    >
      <Upload className="ic lg" aria-hidden="true" style={{ margin: '0 auto 8px' }} />
      <p><b>{label ?? 'Drag and drop your file here, or click to browse'}</b></p>
      {hintText ? <p className="hint">{hintText}</p> : null}
      <input
        ref={inputRef}
        id="file-dropzone-input"
        name="file-dropzone-input"
        type="file"
        accept={accept}
        onChange={handleChange}
        disabled={disabled}
        className="sr"
        aria-hidden="true"
        aria-label={label ?? 'Upload a file'}
        tabIndex={-1}
      />
    </div>
  )
}
