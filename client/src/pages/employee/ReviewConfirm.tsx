import { useEffect, useState } from 'react'
import { cvApi } from '../../features/cv/api'
import { MLReviewPanel } from '../../components/domain/MLReviewPanel'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'

export default function ReviewConfirm() {
  const [fields, setFields] = useState<Record<string, unknown> | null>(null)
  const [suggested, setSuggested] = useState<string | undefined>(undefined)
  const [loading, setLoading] = useState(true)
  const [err, setErr] = useState<string | null>(null)
  useEffect(() => {
    cvApi.extraction().then((ex) => {
      setFields(ex.fields ?? {})
      setSuggested(ex.suggested_category)
    }).catch((e) => setErr(String(e))).finally(() => setLoading(false))
  }, [])
  if (loading) return <LoadingState />
  if (err || !fields) return <ErrorState message={err ?? 'No extraction'} />
  return (
    <div>
      <h1>Review & Confirm</h1>
      <MLReviewPanel fields={fields} suggestedCategory={suggested} onConfirm={async (f) => {
        await cvApi.confirmProfile(f)
      }} />
    </div>
  )
}