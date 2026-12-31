import { useMemo } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { discoveryApi } from '../../features/discovery/api'
import { apiClient } from '../../lib/api/client'
import { Button } from '../../components/ui/Button'
import { MoneyText } from '../../components/ui/MoneyText'
import { EntitlementBadge } from '../../components/ui/EntitlementBadge'
import { ErrorState, LoadingState } from '../../components/ui/StateViews'
import {
  ToastView,
  errorInfo,
  initials,
  normalizePage,
  useLocalToast,
  type BackendCart,
  type BackendPreview,
} from './shared'

interface ExperienceItem {
  id: number
  title?: string
  company?: string
  start_date?: string | null
  end_date?: string | null
  is_current?: boolean
  description?: string
}

interface EducationItem {
  id: number
  institution?: string
  field_of_study?: string
  start_date?: string | null
  end_date?: string | null
  grade?: string
}

interface BackendFullProfile {
  id: number
  headline?: string | null
  summary?: string | null
  city?: string | null
  country?: string | null
  experience_months?: number | null
  job_status?: string | null
  category?: number | null
  subcategory?: number | null
  skills?: number[]
  experiences?: ExperienceItem[]
  educations?: EducationItem[]
}

interface CatalogCategoryLite {
  id: number
  name: string
  subcategories?: { id: number; name: string }[]
}
interface CatalogSkillLite {
  id: number
  name: string
}

function dateRange(start?: string | null, end?: string | null, isCurrent?: boolean): string {
  const s = start ? start.slice(0, 10) : ''
  const e = end ? end.slice(0, 10) : isCurrent ? 'Present' : ''
  if (s && e) return `${s} – ${e}`
  return s || e
}

export default function CandidateFull() {
  const { id } = useParams()
  const numId = Number(id)
  const qc = useQueryClient()
  const { toast, show, showError } = useLocalToast()

  const fullQ = useQuery({
    queryKey: ['discovery', 'full', numId],
    queryFn: async () => (await discoveryApi.full(numId!)) as unknown as BackendFullProfile,
    enabled: !!numId,
    retry: false,
  })
  // Preview is fetched in parallel for the locked view's price/CTA. It is the
  // only data ever rendered when the full profile is not entitled.
  const previewQ = useQuery({
    queryKey: ['discovery', 'preview', numId],
    queryFn: async () => (await discoveryApi.preview(numId!)) as unknown as BackendPreview,
    enabled: !!numId,
    retry: false,
  })
  const cartQ = useQuery({
    queryKey: ['discovery', 'cart'],
    queryFn: async () => (await discoveryApi.cart()) as unknown as BackendCart,
  })
  const inCart = useMemo(
    () => (cartQ.data?.items ?? []).some((i) => String(i.employee?.id) === String(numId)),
    [cartQ.data, id],
  )

  // Best-effort catalog lookups so category/skill ids render as names.
  const categoriesQ = useQuery({
    queryKey: ['catalog', 'categories'],
    queryFn: async () =>
      normalizePage<CatalogCategoryLite>(
        await apiClient.get<unknown>('/v1/catalog/categories?page=1&page_size=50'),
      ).results,
  })
  const skillsQ = useQuery({
    queryKey: ['catalog', 'skills'],
    queryFn: async () =>
      normalizePage<CatalogSkillLite>(
        await apiClient.get<unknown>('/v1/catalog/skills?page=1&page_size=50'),
      ).results,
  })
  const categoryNames = useMemo(() => {
    const cats = new Map<number, string>()
    const subs = new Map<number, string>()
    for (const c of categoriesQ.data ?? []) {
      cats.set(c.id, c.name)
      for (const s of c.subcategories ?? []) subs.set(s.id, s.name)
    }
    return { cats, subs }
  }, [categoriesQ.data])
  const skillNames = useMemo(() => {
    const m = new Map<number, string>()
    for (const s of skillsQ.data ?? []) m.set(s.id, s.name)
    return m
  }, [skillsQ.data])

  const addMut = useMutation({
    mutationFn: () => discoveryApi.addToCart(numId),
    onSuccess: () => {
      show('Added to cart')
      void qc.invalidateQueries({ queryKey: ['discovery', 'cart'] })
    },
    onError: (err) => showError(err, 'Could not add this candidate to the cart.'),
  })

  const downloadMut = useMutation({
    mutationFn: async () =>
      apiClient.post<{ download_url: string; cv_version: number; expires_in: number }>(
        `/v1/discovery/candidates/${numId}/cv/download`,
        {},
      ),
    onSuccess: (res) => {
      if (res?.download_url) {
        window.open(res.download_url, '_blank', 'noopener,noreferrer')
        show('Download recorded')
        void qc.invalidateQueries({ queryKey: ['payments', 'downloads'] })
      } else {
        show('CV is not available for download.', 'error')
      }
    },
    onError: (err) => {
      const info = errorInfo(err)
      show(
        info.status === 404
          ? 'CV not available. The download could not be recorded.'
          : info.message || 'CV download failed. Please try again.',
        'error',
      )
    },
  })

  if (fullQ.isLoading) {
    return <div className="page" aria-busy="true"><LoadingState /></div>
  }

  // Locked view: the full-profile request returned 404 (no entitlement or not
  // discoverable). Render ONLY preview-derived data — never any protected
  // field from a full-profile payload.
  if (fullQ.isError) {
    const info = errorInfo(fullQ.error)
    if (info.status !== 404) {
      return (
        <div className="page">
          <ToastView toast={toast} />
          <ErrorState message="This profile could not be loaded." />
          <Button onClick={() => void fullQ.refetch()}>Retry</Button>
        </div>
      )
    }
    const p = previewQ.data
    return (
      <div className="page">
        <ToastView toast={toast} />
        <Link to="/employer/search">← Back to search</Link>
        <div className="lockbox">
          <span className="ic" aria-hidden="true">🔒</span>
          <h1>Full profile available after purchase</h1>
          {p && (
            <>
              <div className="avatar" aria-hidden="true">{initials(p.anonymous_label)}</div>
              <p><strong>{p.anonymous_label}</strong></p>
              {p.headline && <p>{p.headline}</p>}
              {p.category && <span className="chip">{p.category}</span>}
              <p className="small mut">
                {[p.city, p.experience_months != null ? `${p.experience_months} months experience` : null]
                  .filter(Boolean)
                  .join(' · ')}
              </p>
              {p.price_paise != null && (
                <p className="price"><MoneyText paise={p.price_paise} /></p>
              )}
            </>
          )}
          <p>Contact details, work history, education and the CV unlock after purchase.</p>
          <div className="row">
            {inCart ? (
              <Link className="btn pri" to="/employer/cart">View cart</Link>
            ) : (
              <Button onClick={() => addMut.mutate()} disabled={addMut.isPending || !p}>
                {addMut.isPending ? 'Adding…' : 'Add to cart'}
              </Button>
            )}
            <Link className="btn sec" to={`/employer/candidates/${numId}/preview`}>View preview</Link>
          </div>
          {previewQ.isLoading && <p className="small mut">Loading preview…</p>}
        </div>
      </div>
    )
  }

  const profile = fullQ.data
  if (!profile) return <div className="page"><ErrorState message="Profile not found." /></div>

  const categoryLabel = profile.category != null ? (categoryNames.cats.get(profile.category) ?? null) : null
  const subcategoryLabel =
    profile.subcategory != null ? (categoryNames.subs.get(profile.subcategory) ?? null) : null
  const skillLabels = (profile.skills ?? []).map((sid) => skillNames.get(sid) ?? `Skill ${sid}`)

  return (
    <div className="page">
      <ToastView toast={toast} />
      <Link to="/employer/search">← Back to search</Link>

      <article className="card">
        <div className="row">
          <EntitlementBadge entitled />
        </div>
        <h1>{profile.headline || 'Candidate profile'}</h1>
        <p className="small mut">
          {[profile.city, profile.country, profile.experience_months != null ? `${profile.experience_months} months experience` : null]
            .filter(Boolean)
            .join(' · ')}
        </p>
        {(categoryLabel || subcategoryLabel) && (
          <p className="small">
            {categoryLabel && <span className="chip">{categoryLabel}</span>}
            {subcategoryLabel && <span className="chip">{subcategoryLabel}</span>}
          </p>
        )}
        {skillLabels.length > 0 && (
          <p className="small">
            {skillLabels.map((s) => (
              <span key={s} className="chip">{s}</span>
            ))}
          </p>
        )}
        {profile.job_status && <p className="small mut">Status: {profile.job_status}</p>}
        {profile.summary && <p>{profile.summary}</p>}

        <div className="row">
          <Button onClick={() => downloadMut.mutate()} disabled={downloadMut.isPending}>
            {downloadMut.isPending ? 'Preparing…' : 'Download CV'}
          </Button>
        </div>
        {downloadMut.isError && (
          <p className="alert a-err" role="alert">CV not available. The download could not be recorded.</p>
        )}
      </article>

      <section aria-labelledby="exp-heading">
        <h2 id="exp-heading">Experience</h2>
        {(profile.experiences?.length ?? 0) === 0 ? (
          <p className="mut">No experience listed.</p>
        ) : (
          <ul>
            {(profile.experiences ?? []).map((exp) => (
              <li key={exp.id} className="card">
                <strong>{exp.title}</strong>
                {exp.company && <span> — {exp.company}</span>}
                <span className="small mut">{dateRange(exp.start_date, exp.end_date, exp.is_current)}</span>
                {exp.description && <p>{exp.description}</p>}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="edu-heading">
        <h2 id="edu-heading">Education</h2>
        {(profile.educations?.length ?? 0) === 0 ? (
          <p className="mut">No education listed.</p>
        ) : (
          <ul>
            {(profile.educations ?? []).map((edu) => (
              <li key={edu.id} className="card">
                <strong>{edu.institution}</strong>
                {edu.field_of_study && <span> — {edu.field_of_study}</span>}
                <span className="small mut">{dateRange(edu.start_date, edu.end_date)}</span>
                {edu.grade && <p className="small">Grade: {edu.grade}</p>}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  )
}
