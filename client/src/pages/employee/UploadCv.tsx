import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import { cvApi } from '../../features/cv/api'
import { FileDropzone } from '../../components/ui/FileDropzone'
import { UploadProgress } from '../../components/ui/UploadProgress'
import { Button } from '../../components/ui/Button'
import { useToast } from '../../components/ui/Toast'
import { errorMessage } from '../../lib/api/errors'
import { PageHead, sleep } from './shared'

const MAX_POLLS = 40
const POLL_MS = 3000
const MIME_BY_EXT: Record<string, string> = {
  pdf: 'application/pdf',
  docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
}

type Phase = 'idle' | 'uploading' | 'processing' | 'failed' | 'timeout'

function validateCvFile(file: File): string | null {
  const ext = file.name.split('.').pop()?.toLowerCase() ?? ''
  if (ext !== 'pdf' && ext !== 'docx') return 'Please choose a PDF or DOCX file.'
  if (file.size < 1) return 'That file is empty. Please choose a different file.'
  return null
}

export default function UploadCv() {
  const navigate = useNavigate()
  const toast = useToast()
  const queryClient = useQueryClient()
  const [phase, setPhase] = useState<Phase>('idle')
  const [statusText, setStatusText] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)
  const cancelledRef = useRef(false)
  const busyRef = useRef(false)

  useEffect(() => {
    cancelledRef.current = false
    return () => {
      cancelledRef.current = true
    }
  }, [])

  function reset() {
    if (busyRef.current) return
    setPhase('idle')
    setStatusText(null)
    setError(null)
    setAttempt(0)
  }

  async function handleFile(file: File) {
    if (busyRef.current) return
    setError(null)
    setStatusText(null)
    const validationError = validateCvFile(file)
    if (validationError) {
      setPhase('failed')
      setError(validationError)
      return
    }
    busyRef.current = true
    setPhase('uploading')
    setStatusText('Uploading your CV…')
    try {
      const intent = await cvApi.uploadIntent({
        filename: file.name,
        content_type: file.type || MIME_BY_EXT[file.name.split('.').pop()?.toLowerCase() ?? ''] || '',
        size_bytes: file.size,
      })
      if (cancelledRef.current) return

      const form = new FormData()
      for (const [key, value] of Object.entries(intent.fields)) {
        form.append(key, value)
      }
      form.append('file', file)
      const uploadRes = await fetch(intent.url, {
        method: 'POST',
        body: form,
        credentials: 'omit',
      })
      if (cancelledRef.current) return
      if (!uploadRes.ok) {
        throw new Error('Uploading your file to storage failed. Please try again.')
      }

      await cvApi.confirmUpload({ intent_id: intent.intent_id })
      if (cancelledRef.current) return
      await queryClient.invalidateQueries({ queryKey: ['employee', 'cv-list'] })
      await queryClient.invalidateQueries({ queryKey: ['employee', 'dashboard'] })

      setPhase('processing')
      setStatusText('Queued for processing. Extracting your details…')

      for (let i = 1; i <= MAX_POLLS; i += 1) {
        if (cancelledRef.current) return
        setAttempt(i)
        const [versions, extraction] = await Promise.all([
          cvApi.list().catch(() => null),
          cvApi.extraction().catch(() => null),
        ])
        if (cancelledRef.current) return

        const latestUploaded =
          versions?.find((v) => v.kind === 'uploaded' && v.is_current) ??
          versions?.find((v) => v.kind === 'uploaded')
        const status = latestUploaded?.extraction_status
        const hasFields =
          extraction !== null &&
          typeof extraction.extracted_fields === 'object' &&
          extraction.extracted_fields !== null &&
          Object.keys(extraction.extracted_fields).length > 0

        if (status === 'failed') {
          setPhase('failed')
          setError('We could not read that CV. Please try a different PDF or DOCX file, then upload again.')
          return
        }
        if ((status === 'extracted' || status === 'confirmed' || hasFields) && hasFields) {
          await queryClient.invalidateQueries({ queryKey: ['employee', 'extraction'] })
          await queryClient.invalidateQueries({ queryKey: ['employee', 'cv-list'] })
          await queryClient.invalidateQueries({ queryKey: ['employee', 'dashboard'] })
          toast('Extraction complete. Please review your details.')
          navigate('/employee/review-confirm', { replace: true })
          return
        }
        if (status === 'confirmed') {
          toast('This CV is already confirmed.')
          navigate('/employee/review-confirm', { replace: true })
          return
        }
        setStatusText(
          status === 'processing'
            ? 'Processing your CV… this usually takes under a minute.'
            : 'Queued for processing… this usually takes under a minute.',
        )
        await sleep(POLL_MS)
      }
      if (cancelledRef.current) return
      setPhase('timeout')
      setError('Processing is taking longer than usual. Your CV was uploaded — check again shortly, or upload a new CV.')
    } catch (err) {
      if (cancelledRef.current) return
      setPhase('failed')
      setError(errorMessage(err))
    } finally {
      busyRef.current = false
    }
  }

  const busy = phase === 'uploading' || phase === 'processing'

  return (
    <>
      <PageHead
        title="Upload CV"
        sub="Upload a PDF or DOCX CV within the administrator-set size limit. We extract your details for you to review — nothing is published until you confirm."
      />

      {error ? (
        <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
          <div>
            <p>
              <b>Upload did not complete.</b>
            </p>
            <p>{error}</p>
            {(phase === 'failed' || phase === 'timeout') && (
              <p style={{ marginTop: 10 }}>
                <Button size="sm" onClick={reset}>
                  Upload a new CV
                </Button>
              </p>
            )}
          </div>
        </div>
      ) : null}

      <div className="card">
        <FileDropzone
          accept=".pdf,.docx"
          onFile={(file) => {
            void handleFile(file)
          }}
          label="Drag and drop your CV here, or click to browse"
          hint="PDF or DOCX, up to 10 MB"
          disabled={busy}
        />
        {busy || statusText ? (
          <div style={{ marginTop: 16 }}>
            <UploadProgress indeterminate={busy} value={busy ? undefined : 100} />
            <p className="small mut" role="status" aria-live="polite" style={{ marginTop: 8 }}>
              {statusText}
              {phase === 'processing' ? ` Checking again shortly (${attempt}/${MAX_POLLS}).` : null}
            </p>
          </div>
        ) : null}
        <p className="small mut" style={{ marginTop: 16 }}>
          After upload, you will review every extracted detail before anything is saved to your profile. Already
          have a CV? <Link to="/employee/cv-versions">View your CV versions</Link>.
        </p>
      </div>
    </>
  )
}
