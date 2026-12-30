import { useState } from 'react'
import { cvApi } from '../../features/cv/api'
import { FileDropzone } from '../../components/ui/FileDropzone'
import { UploadStatus } from '../../components/ui/UploadStatus'

export default function UploadCv() {
  const [status, setStatus] = useState<'queued' | 'processing' | 'failed' | 'manual-entry' | 'ready'>('queued')
  const [limit, setLimit] = useState<number | undefined>(undefined)
  const [error, setError] = useState<string | null>(null)

  const handleFile = async (file: File) => {
    setStatus('processing')
    setError(null)
    try {
      const intent = await cvApi.uploadIntent({ filename: file.name, contentType: file.type, size: file.size })
      setLimit(intent.server_limit)
      await fetch(intent.presigned_url, { method: 'PUT', body: file, headers: { 'Content-Type': file.type } })
      await cvApi.confirmUpload({ file_ref: intent.file_ref })
      // poll extraction
      let attempts = 0
      const poll = async (): Promise<void> => {
        const ex = await cvApi.extraction()
        if (ex.status === 'ready') { setStatus('ready'); return }
        if (ex.status === 'failed') { setStatus('manual-entry'); return }
        attempts += 1
        const delay = Math.min(8000, 2000 * Math.pow(2, attempts - 1))
        await new Promise((r) => setTimeout(r, delay))
        await poll()
      }
      await poll()
    } catch (e) {
      setError(String(e))
      setStatus('failed')
    }
  }

  return (
    <div>
      <h1>Upload CV</h1>
      <FileDropzone accept=".pdf,.docx" maxSize={limit} onFile={handleFile} label="Drop or select CV" />
      <UploadStatus status={status} message={error ?? undefined} />
    </div>
  )
}