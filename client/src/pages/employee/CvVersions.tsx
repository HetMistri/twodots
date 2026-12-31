import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { FileText, Upload, Download, RefreshCw } from 'lucide-react'
import { cvApi } from '../../features/cv/api'
import type { EmployeeCV } from '../../features/cv/types'
import { LoadingState, ErrorState, EmptyState } from '../../components/ui/StateViews'
import { useToast } from '../../components/ui/Toast'
import { statusBadgeClass, formatDateTime } from './shared'
import { humanize } from './shared'

export default function CvVersions() {
  const navigate = useNavigate()
  const toast = useToast()
  const [versions, setVersions] = useState<EmployeeCV[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [generating, setGenerating] = useState(false)

  const load = async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await cvApi.list()
      setVersions(Array.isArray(data) ? data : [])
    } catch (e) {
      setError((e as Error).message || 'Failed to load CV versions')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const handleDownload = async (id: number) => {
    try {
      const res = await cvApi.download(id)
      window.open(res.download_url, '_blank')
    } catch (e) {
      toast((e as Error).message || 'Download failed')
    }
  }

  const handleGenerate = async () => {
    setGenerating(true)
    try {
      const { profile_version: targetProfileVersion } = await cvApi.generate()
      toast('Generation queued')
      let tries = 0
      while (tries < 20) {
        tries += 1
        await new Promise((r) => setTimeout(r, 3000))
        const data = await cvApi.list()
        setVersions(Array.isArray(data) ? data : [])
        const generated = (Array.isArray(data) ? data : []).find(
          (version) =>
            version.kind === 'generated' &&
            version.profile_version === targetProfileVersion,
        )
        if (generated?.generation_status === 'ready') {
          toast('Generated CV is ready to download')
          return
        }
        if (generated?.generation_status === 'failed') {
          toast('CV generation failed. Please try again.')
          return
        }
      }
      toast('CV generation is taking longer than usual. Check back shortly.')
    } catch (e) {
      toast((e as Error).message || 'Generation failed')
    } finally {
      setGenerating(false)
    }
  }

  if (loading) return <LoadingState />
  if (error) return <ErrorState message={error} onRetry={load} />
  if (versions.length === 0) return (
    <div className="page">
      <article>
        <div className="pagehead">
          <div><h1>CV versions</h1></div>
        </div>
        <EmptyState title="No CV uploaded yet" message="Upload a PDF or DOCX to get started." />
        <button className="btn pri sm" type="button" onClick={() => navigate('/employee/upload-cv')}>Upload CV</button>
      </article>
    </div>
  )

  const current = versions.find((v) => v.kind === 'generated' && v.is_current)

  return (
    <div className="page">
      <article>
        <div className="pagehead">
          <div><h1>CV versions</h1></div>
          <div className="acts">
            <button className="btn pri sm" onClick={() => navigate('/employee/upload-cv')}><Upload className="ic sm" /> Upload new version</button>
          </div>
        </div>
        <div className="card" style={{ marginBottom: 16 }}>
          <div className="spread">
            <div><h3>Generated CV</h3><p className="cap">Built from your confirmed profile. Download unlocks only when it is ready.</p></div>
            <span className={statusBadgeClass(current?.generation_status ?? '')}>{humanize(current?.generation_status ?? 'not generated')}</span>
          </div>
          <div className="row" style={{ marginTop: 14 }}>
            <button className="btn pri sm" type="button" onClick={() => current && handleDownload(current.id)} disabled={generating || (current?.generation_status !== 'ready')}>
              <Download className="ic sm" /> Download generated CV
            </button>
            <button className="btn sec sm" type="button" onClick={handleGenerate} disabled={generating}>
              <RefreshCw className="ic sm" /> {generating ? 'Regenerating…' : 'Regenerate'}
            </button>
            <span className="cap">States: queued · generating · ready · failed</span>
          </div>
        </div>
        <div className="tblwrap" tabIndex={0} aria-label="CV version history table, scrollable">
          <table>
            <thead><tr><th>Version</th><th>File</th><th>Uploaded</th><th>Status</th><th className="r">Action</th></tr></thead>
            <tbody>
              {versions.map((v) => (
                <tr key={v.id}>
                  <td><b style={{ color: 'var(--ink-900)' }}>{v.version} {v.is_current ? '· Current' : ''}</b></td>
                  <td>{v.kind === 'generated' ? 'Generated profile CV' : 'Uploaded source CV'} <span className="cap">{v.size_bytes ? `${Math.round(v.size_bytes / 1024)} KB` : ''}</span></td>
                  <td>{formatDateTime(v.uploaded_at)}</td>
                  <td><span className={statusBadgeClass(v.kind === 'generated' ? v.generation_status : v.extraction_status)}>{humanize(v.kind === 'generated' ? v.generation_status : v.extraction_status)}</span></td>
                  <td className="r">{v.kind === 'generated' && v.generation_status === 'ready' ? <button className="btn ghost sm" onClick={() => handleDownload(v.id)}><FileText className="ic sm" /> View</button> : v.kind === 'uploaded' ? <span className="cap">Private source file</span> : <span className="cap">Not ready</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="tbl-cap"><span>Exact version is stamped on every employer download log.</span><span>Downloads require a purchase access — enforced server-side.</span></div>
        </div>
      </article>
    </div>
  )
}
