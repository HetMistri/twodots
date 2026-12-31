import { useMemo, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { cvApi } from '../../features/cv/api'
import { catalogApi } from '../../features/catalog/api'
import type { Category, Skill } from '../../features/catalog/types'
import type { CvExtraction, EmployeeCV } from '../../features/cv/types'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { LoadingState, ErrorState, EmptyState } from '../../components/ui/StateViews'
import { UploadProgress } from '../../components/ui/UploadProgress'
import { useToast } from '../../components/ui/Toast'
import { errorMessage, firstFieldError } from '../../lib/api/errors'
import { JOB_STATUSES, PageHead, fetchAllPages, humanize } from './shared'

const MAX_POLLS = 40
const POLL_MS = 3000
const EMPTY_FIELDS: Record<string, unknown> = {}
const NON_SCALAR_KEYS = new Set(['skills', 'experience', 'education'])
const PREFERRED_SCALAR_ORDER = [
  'name',
  'email',
  'phone',
  'headline',
  'summary',
  'city',
  'country',
  'experience_months',
  'expected_salary_paise',
  'job_status',
]

function latestUploaded(versions: EmployeeCV[] | undefined): EmployeeCV | undefined {
  if (!versions) return undefined
  return versions.find((v) => v.kind === 'uploaded' && v.is_current) ?? versions.find((v) => v.kind === 'uploaded')
}

function scalarKeys(fields: Record<string, unknown>): string[] {
  const present = Object.keys(fields).filter((key) => {
    if (NON_SCALAR_KEYS.has(key)) return false
    const value = fields[key]
    return value === null || typeof value === 'string' || typeof value === 'number' || typeof value === 'boolean'
  })
  const preferred = PREFERRED_SCALAR_ORDER.filter((k) => present.includes(k))
  const rest = present.filter((k) => !PREFERRED_SCALAR_ORDER.includes(k))
  return [...preferred, ...rest]
}

function labelForKey(key: string): string {
  if (key === 'expected_salary_paise') return 'Expected salary (₹)'
  return humanize(key)
}

/* Read-only one-line summary of an extracted experience/education entry. */
function entrySummary(entry: unknown): string {
  if (typeof entry === 'string') return entry
  if (typeof entry !== 'object' || entry === null) return String(entry)
  const obj = entry as Record<string, unknown>
  const head = [obj.title, obj.company, obj.degree, obj.institution, obj.name]
    .filter((v) => typeof v === 'string' && v.trim() !== '')
    .join(' — ')
  const dates = [obj.start_date, obj.end_date].filter((v) => typeof v === 'string' && v !== '').join(' to ')
  if (head) return dates ? `${head} (${dates})` : head
  return Object.entries(obj)
    .filter(([, v]) => v !== null && v !== '' && typeof v !== 'object')
    .map(([k, v]) => `${humanize(k)}: ${String(v)}`)
    .join(' · ')
}

function ReviewForm({
  extraction,
  categories,
  catalogSkills,
}: {
  extraction: CvExtraction
  categories: Category[]
  catalogSkills: Skill[]
}) {
  const toast = useToast()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const fields = extraction.extracted_fields ?? EMPTY_FIELDS
  const keys = useMemo(() => scalarKeys(fields), [fields])

  const [scalarText, setScalarText] = useState<Record<string, string>>(() => {
    const init: Record<string, string> = {}
    for (const key of scalarKeys(fields)) {
      const value = fields[key]
      if (key === 'expected_salary_paise' && typeof value === 'number') {
        init[key] = String(value / 100)
      } else {
        init[key] = value === null || value === undefined ? '' : String(value)
      }
    }
    return init
  })

  const initialSkillNames = useMemo<string[]>(() => {
    if (extraction.skills && extraction.skills.length > 0) {
      return extraction.skills.map((s) => s.name)
    }
    const raw = fields.skills
    if (!Array.isArray(raw)) return []
    const byId = new Map((extraction.skills ?? []).map((s) => [s.skill_id, s.name] as const))
    const names: string[] = []
    for (const entry of raw) {
      if (typeof entry === 'string' && entry.trim() !== '') names.push(entry.trim())
      else if (typeof entry === 'number') names.push(byId.get(entry) ?? String(entry))
    }
    return names
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const [skillNames, setSkillNames] = useState<string[]>(initialSkillNames)
  const [selectedCategory, setSelectedCategory] = useState<string>(
    extraction.suggested_category === null ? '' : String(extraction.suggested_category),
  )
  const [addSkillId, setAddSkillId] = useState<string>('')
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [confirming, setConfirming] = useState(false)

  const catalogByLowerName = useMemo(() => {
    const map = new Map<string, Skill>()
    for (const skill of catalogSkills) map.set(skill.name.trim().toLowerCase(), skill)
    return map
  }, [catalogSkills])

  const reviewByLowerName = useMemo(() => {
    const map = new Map<string, boolean>()
    for (const s of extraction.skills ?? []) map.set(s.name.trim().toLowerCase(), s.in_catalog)
    return map
  }, [extraction.skills])

  function removeSkill(name: string) {
    setSkillNames((prev) => prev.filter((n) => n.toLowerCase() !== name.toLowerCase()))
  }

  function addSkill() {
    const skill = catalogSkills.find((s) => s.id === Number(addSkillId))
    if (!skill) return
    setSkillNames((prev) =>
      prev.some((n) => n.trim().toLowerCase() === skill.name.trim().toLowerCase()) ? prev : [...prev, skill.name],
    )
    setAddSkillId('')
  }

  function buildEditedFields(): Record<string, unknown> {
    const edited: Record<string, unknown> = { ...fields }
    for (const key of keys) {
      const text = scalarText[key] ?? ''
      if (key === 'experience_months') {
        edited[key] = text.trim() === '' ? null : Number.parseInt(text, 10)
      } else if (key === 'expected_salary_paise') {
        edited[key] = text.trim() === '' ? null : Math.round(Number(text) * 100)
      } else if (typeof fields[key] === 'number' && text.trim() !== '' && !Number.isNaN(Number(text))) {
        edited[key] = Number(text)
      } else {
        edited[key] = text
      }
    }
    edited.skills = skillNames
    return edited
  }

  function selectedCategoryId(): number | null {
    if (selectedCategory === '') return null
    const n = Number(selectedCategory)
    return Number.isNaN(n) ? null : n
  }

  async function onSaveCorrections() {
    setFormError(null)
    setSaving(true)
    try {
      await cvApi.patchExtraction({
        extracted_fields: buildEditedFields(),
        suggested_category: selectedCategoryId(),
      })
      toast('Corrections saved.')
      await queryClient.invalidateQueries({ queryKey: ['employee', 'extraction'] })
      await queryClient.invalidateQueries({ queryKey: ['employee', 'cv-list'] })
    } catch (err) {
      setFormError(
        firstFieldError(err, 'extracted_fields') ?? firstFieldError(err, 'suggested_category') ?? errorMessage(err),
      )
    } finally {
      setSaving(false)
    }
  }

  async function onConfirm(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setFormError(null)
    setConfirming(true)
    try {
      // Persist latest edits first so confirmation uses exactly what is on screen.
      await cvApi.patchExtraction({
        extracted_fields: buildEditedFields(),
        suggested_category: selectedCategoryId(),
      })
      await cvApi.confirmProfile({ category_id: selectedCategoryId() })
      toast('Profile confirmed. Your generated CV is being prepared.')
      await queryClient.invalidateQueries({ queryKey: ['employee'] })
      navigate('/employee/cv-versions')
    } catch (err) {
      setFormError(errorMessage(err))
    } finally {
      setConfirming(false)
    }
  }

  const experienceEntries = Array.isArray(fields.experience) ? (fields.experience as unknown[]) : []
  const educationEntries = Array.isArray(fields.education) ? (fields.education as unknown[]) : []
  const busy = saving || confirming

  return (
    <form onSubmit={onConfirm} noValidate>
      {formError ? (
        <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
          <p>{formError}</p>
        </div>
      ) : null}

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="hd">
          <div>
            <h3>Extracted details</h3>
            <p className="sub">These details came from your CV. Correct anything that is wrong or missing.</p>
          </div>
        </div>
        {extraction.primary_category_name || extraction.sub_category_name ? (
          <div className="alert a-info" role="status" style={{ marginBottom: 16 }}>
            <p>
              <b>Suggested category:</b>{' '}
              {[extraction.primary_category_name, extraction.sub_category_name].filter(Boolean).join(' › ')}
              {extraction.ml_model_version ? <span className="mut"> · Model {extraction.ml_model_version}</span> : null}
            </p>
          </div>
        ) : null}
        <div className="frow">
          {keys.map((key) => {
            const id = `review-${key}`
            const label = labelForKey(key)
            if (key === 'job_status') {
              return (
                <div className="field" key={key}>
                  <Label htmlFor={id}>{label}</Label>
                  <select
                    id={id}
                    className="inp"
                    value={scalarText[key] ?? ''}
                    onChange={(e) => setScalarText((prev) => ({ ...prev, [key]: e.target.value }))}
                    disabled={busy}
                  >
                    <option value="">Not specified</option>
                    {JOB_STATUSES.map((s) => (
                      <option key={s.value} value={s.value}>
                        {s.label}
                      </option>
                    ))}
                  </select>
                </div>
              )
            }
            if (key === 'summary') {
              return (
                <div className="field" key={key} style={{ gridColumn: '1 / -1' }}>
                  <Label htmlFor={id}>{label}</Label>
                  <textarea
                    id={id}
                    className="inp"
                    rows={4}
                    value={scalarText[key] ?? ''}
                    onChange={(e) => setScalarText((prev) => ({ ...prev, [key]: e.target.value }))}
                    disabled={busy}
                  />
                </div>
              )
            }
            const isNumberField = key === 'experience_months' || key === 'expected_salary_paise'
            return (
              <div className="field" key={key}>
                <Label htmlFor={id}>{label}</Label>
                <Input
                  id={id}
                  type={isNumberField ? 'number' : 'text'}
                  min={isNumberField ? 0 : undefined}
                  step={key === 'expected_salary_paise' ? '0.01' : undefined}
                  inputMode={key === 'experience_months' ? 'numeric' : key === 'expected_salary_paise' ? 'decimal' : undefined}
                  value={scalarText[key] ?? ''}
                  onChange={(e) => setScalarText((prev) => ({ ...prev, [key]: e.target.value }))}
                  disabled={busy}
                />
                {key === 'expected_salary_paise' ? <p className="hint">Monthly amount in rupees.</p> : null}
              </div>
            )
          })}
        </div>
        {keys.length === 0 ? <p className="small mut">No editable details were extracted from this CV.</p> : null}
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="hd">
          <div>
            <h3>Skills</h3>
            <p className="sub">Remove anything that should not be on your profile. Skills in our catalogue are matched automatically on confirm.</p>
          </div>
        </div>
        {skillNames.length === 0 ? (
          <p className="small mut">No skills yet. Add skills from the list below.</p>
        ) : (
          <div className="row" aria-label="Your extracted skills">
            {skillNames.map((name) => {
              const inCatalog =
                catalogByLowerName.has(name.trim().toLowerCase()) ?? reviewByLowerName.get(name.trim().toLowerCase()) ?? false
              return (
                <span key={name} className="chip">
                  {name}{' '}
                  <span className={`badge ${inCatalog ? 'b-ok' : 'b-neu'}`}>{inCatalog ? 'In catalogue' : 'Not in catalogue'}</span>
                  <button
                    type="button"
                    aria-label={`Remove ${name}`}
                    onClick={() => removeSkill(name)}
                    disabled={busy}
                  >
                    ×
                  </button>
                </span>
              )
            })}
          </div>
        )}
        <div className="frow" style={{ marginTop: 16 }}>
          <div className="field">
            <Label htmlFor="review-add-skill">Add a skill</Label>
            <select
              id="review-add-skill"
              className="inp"
              value={addSkillId}
              onChange={(e) => setAddSkillId(e.target.value)}
              disabled={busy || catalogSkills.length === 0}
            >
              <option value="">Choose a skill…</option>
              {catalogSkills.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </div>
          <div className="field" style={{ display: 'flex', alignItems: 'flex-end' }}>
            <Button type="button" variant="secondary" onClick={addSkill} disabled={busy || addSkillId === ''}>
              Add skill
            </Button>
          </div>
        </div>
      </div>

      <div className="grid g2" style={{ marginBottom: 16 }}>
        <div className="card">
          <h3>Experience found in CV</h3>
          <p className="cap" style={{ marginBottom: 10 }}>Read-only — edit these in your profile after confirming.</p>
          {experienceEntries.length === 0 ? (
            <p className="small mut">No experience entries were detected.</p>
          ) : (
            <ul style={{ margin: 0, paddingLeft: 18 }}>
              {experienceEntries.map((entry, i) => (
                <li key={i} className="small" style={{ marginBottom: 6 }}>{entrySummary(entry)}</li>
              ))}
            </ul>
          )}
        </div>
        <div className="card">
          <h3>Education found in CV</h3>
          <p className="cap" style={{ marginBottom: 10 }}>Read-only — edit these in your profile after confirming.</p>
          {educationEntries.length === 0 ? (
            <p className="small mut">No education entries were detected.</p>
          ) : (
            <ul style={{ margin: 0, paddingLeft: 18 }}>
              {educationEntries.map((entry, i) => (
                <li key={i} className="small" style={{ marginBottom: 6 }}>{entrySummary(entry)}</li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="hd">
          <div>
            <h3>Category</h3>
            <p className="sub">Choose the category employers will find you under. The suggested category is preselected.</p>
          </div>
        </div>
        <div className="field">
          <Label htmlFor="review-category">Category and subcategory</Label>
          <select
            id="review-category"
            className="inp"
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            disabled={busy || categories.length === 0}
          >
            <option value="">No category (unclassified)</option>
            {categories.map((cat) => (
              <optgroup key={cat.id} label={cat.name}>
                {(cat.subcategories ?? []).map((sub) => (
                  <option key={sub.id} value={sub.id}>
                    {sub.name}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
          {extraction.primary_category_name || extraction.sub_category_name ? (
            <p className="hint">
              Suggested from your CV: {[extraction.primary_category_name, extraction.sub_category_name].filter(Boolean).join(' › ')}
            </p>
          ) : null}
        </div>
      </div>

      <div className="row">
        <Button type="button" variant="secondary" onClick={onSaveCorrections} disabled={busy}>
          {saving ? 'Saving…' : 'Save corrections'}
        </Button>
        <Button type="submit" disabled={busy}>
          {confirming ? 'Confirming…' : 'Confirm profile'}
        </Button>
      </div>
      <p className="small mut" style={{ marginTop: 10 }}>
        Confirming saves these details to your profile, sets your category, and starts generating your CV.
      </p>
    </form>
  )
}

export default function ReviewConfirm() {
  const attemptsRef = useRef(0)
  const [pollAttempts, setPollAttempts] = useState(0)
  const listQ = useQuery({
    queryKey: ['employee', 'cv-list'],
    queryFn: async () => {
      attemptsRef.current += 1
      setPollAttempts(attemptsRef.current)
      return cvApi.list()
    },
    refetchInterval: (query) => {
      const status = latestUploaded(query.state.data)?.extraction_status
      if (status !== 'queued' && status !== 'processing') return false
      return attemptsRef.current < MAX_POLLS ? POLL_MS : false
    },
  })
  const extractionQ = useQuery({
    queryKey: ['employee', 'extraction'],
    queryFn: () => cvApi.extraction(),
    enabled: !listQ.isLoading,
  })
  const categoriesQ = useQuery({
    queryKey: ['employee', 'catalog-categories'],
    queryFn: () => fetchAllPages<Category>((page) => catalogApi.categories({ is_active: true, page, page_size: 50 })),
  })
  const skillsQ = useQuery({
    queryKey: ['employee', 'catalog-skills'],
    queryFn: () => fetchAllPages<Skill>((page) => catalogApi.skills({ is_active: true, page, page_size: 50 })),
  })

  if (listQ.isLoading) return <LoadingState label="Loading your CV extraction" />

  const latest = latestUploaded(listQ.data)
  const status = latest?.extraction_status

  return (
    <>
      <PageHead
        title="Review & confirm"
        sub="Check the details extracted from your CV, correct them, choose a category, then confirm your profile."
        acts={
          <Link className="btn sec" to="/employee/upload-cv">
            Upload a different CV
          </Link>
        }
      />

      {listQ.isError ? (
        <ErrorState
          message={errorMessage(listQ.error)}
          onRetry={async () => {
            attemptsRef.current = 0
            setPollAttempts(0)
            await listQ.refetch()
          }}
        />
      ) : !latest ? (
        <EmptyState
          title="No CV uploaded yet"
          message="Upload a CV so we can extract your details for review."
          actionLabel="Upload CV"
          onAction={() => {
            window.location.pathname = '/employee/upload-cv'
          }}
        />
      ) : status === 'queued' || status === 'processing' ? (
        <div className="card">
          <h3>{status === 'processing' ? 'Processing your CV…' : 'Queued for processing…'}</h3>
          <p className="small mut" style={{ marginTop: 6 }}>
            We are extracting your details. This usually takes under a minute — this page will update automatically.
          </p>
          <div style={{ marginTop: 16 }}>
            <UploadProgress indeterminate />
          </div>
          <p className="small mut" role="status" aria-live="polite" style={{ marginTop: 8 }}>
            Checking again shortly ({Math.min(pollAttempts, MAX_POLLS)}/{MAX_POLLS}).
          </p>
          {pollAttempts >= MAX_POLLS ? (
            <div className="alert a-warn" role="alert" style={{ marginTop: 16 }}>
              <div>
                <p>Processing is taking longer than usual.</p>
                <p style={{ marginTop: 8 }}>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={async () => {
                      attemptsRef.current = 0
                      setPollAttempts(0)
                      await listQ.refetch()
                      await extractionQ.refetch()
                    }}
                  >
                    Check again
                  </Button>
                </p>
              </div>
            </div>
          ) : null}
        </div>
      ) : status === 'failed' ? (
        <div className="alert a-err" role="alert">
          <div>
            <p>
              <b>We could not extract details from that CV.</b>
            </p>
            <p>Please upload a different PDF or DOCX file and try again.</p>
            <p style={{ marginTop: 10 }}>
              <Link className="btn pri" to="/employee/upload-cv">
                Upload a new CV
              </Link>
            </p>
          </div>
        </div>
      ) : status === 'confirmed' ? (
        <div className="alert a-ok" role="status">
          <div>
            <p>
              <b>Your profile is already confirmed.</b>
            </p>
            <p>This CV&apos;s details have been confirmed. Upload a new CV to review and confirm updated details.</p>
            <div className="row" style={{ marginTop: 10 }}>
              <Link className="btn pri" to="/employee">
                Go to dashboard
              </Link>
              <Link className="btn sec" to="/employee/cv-versions">
                View CV versions
              </Link>
            </div>
          </div>
        </div>
      ) : status === 'not_applicable' ? (
        <div className="alert a-info" role="status">
          <div>
            <p>
              <b>Nothing to review for this CV.</b>
            </p>
            <p>Upload a CV to extract and review your profile details.</p>
            <p style={{ marginTop: 10 }}>
              <Link className="btn pri" to="/employee/upload-cv">
                Upload CV
              </Link>
            </p>
          </div>
        </div>
      ) : extractionQ.isLoading ? (
        <LoadingState label="Loading extracted details" />
      ) : extractionQ.isError || !extractionQ.data ? (
        <ErrorState
          message={extractionQ.error ? errorMessage(extractionQ.error) : 'Extracted details could not be loaded.'}
          onRetry={async () => {
            await extractionQ.refetch()
          }}
        />
      ) : (
        <ReviewForm
          key={`${latest.id}-${status}`}
          extraction={extractionQ.data}
          categories={categoriesQ.data ?? []}
          catalogSkills={skillsQ.data ?? []}
        />
      )}
    </>
  )
}
