import { useEffect, useState } from 'react'
import { cvApi } from '../../features/cv/api'
import { LoadingState } from '../../components/ui/StateViews'
import type { CvVersion } from '../../features/cv/types'

export default function CvVersions() {
  const [versions, setVersions] = useState<CvVersion[]>([])
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    cvApi.list().then(setVersions).finally(() => setLoading(false))
  }, [])
  if (loading) return <LoadingState />
  return (
    <div>
      <h1>CV Versions</h1>
      <button type="button" onClick={() => cvApi.generate()}>Generate CV</button>
      <ul>{versions.map((v) => <li key={v.id}>{v.filename ?? v.id} — {v.created_at}</li>)}</ul>
    </div>
  )
}