import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { z } from 'zod'
import { employeeApi } from '../../features/employee/api'
import { authApi } from '../../features/auth/api'
import { catalogApi } from '../../features/catalog/api'
import type { EmployeeProfile } from '../../features/employee/types'
import type { Category, Skill } from '../../features/catalog/types'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'
import { useToast } from '../../components/ui/Toast'
import { errorMessage, firstFieldError } from '../../lib/api/errors'
import { JOB_STATUSES, PageHead, fetchAllPages } from './shared'

const JOB_VALUES = JOB_STATUSES.map((s) => s.value) as unknown as [string, ...string[]]

const basicSchema = z.object({
  full_name: z.string().trim().min(1, 'Full name is required.').max(150, 'Full name is too long.'),
  phone: z.string().trim().max(20, 'Phone number is too long.'),
})

const professionalSchema = z.object({
  headline: z.string().trim().max(255, 'Headline is too long.'),
  summary: z.string().max(5000, 'Summary is too long.'),
  city: z.string().trim().max(100, 'City is too long.'),
  country: z.string().trim().max(100, 'Country is too long.'),
  experience_months: z
    .string()
    .trim()
    .refine((v) => v === '' || (/^\d+$/.test(v) && Number(v) >= 0), 'Enter a whole number of months, or leave blank.'),
  salary_rupees: z
    .string()
    .trim()
    .refine(
      (v) => v === '' || (!Number.isNaN(Number(v)) && Number(v) > 0),
      'Enter a salary greater than zero, or leave blank.',
    ),
  job_status: z.enum(JOB_VALUES, { message: 'Choose a job status.' }),
})

type FieldErrors = Record<string, string>

function issuesToFieldErrors(err: z.ZodError): FieldErrors {
  const out: FieldErrors = {}
  for (const issue of err.issues) {
    const key = String(issue.path[0] ?? 'form')
    if (!out[key]) out[key] = issue.message
  }
  return out
}

function serverFieldError(err: unknown, field: string): string | undefined {
  return firstFieldError(err, field)
}

function BasicInfoCard({ initial }: { initial: { full_name: string; phone: string } }) {
  const toast = useToast()
  const queryClient = useQueryClient()
  const [fullName, setFullName] = useState(initial.full_name)
  const [phone, setPhone] = useState(initial.phone)
  const [errors, setErrors] = useState<FieldErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setFormError(null)
    const parsed = basicSchema.safeParse({ full_name: fullName, phone })
    if (!parsed.success) {
      setErrors(issuesToFieldErrors(parsed.error))
      return
    }
    setErrors({})
    setSaving(true)
    try {
      await authApi.updateMeProfile({ full_name: parsed.data.full_name, phone: parsed.data.phone })
      toast('Basic info saved.')
      await queryClient.invalidateQueries({ queryKey: ['employee', 'me-profile'] })
    } catch (err) {
      setErrors({
        full_name: serverFieldError(err, 'full_name') ?? '',
        phone: serverFieldError(err, 'phone') ?? '',
      })
      setFormError(errorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="card" onSubmit={onSubmit} noValidate>
      <div className="hd">
        <div>
          <h3>Basic info</h3>
          <p className="sub">Your name and phone number on your account.</p>
        </div>
      </div>
      {formError ? (
        <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
          <p>{formError}</p>
        </div>
      ) : null}
      <div className="frow">
        <div className="field">
          <Label htmlFor="profile-full-name">
            Full name <span className="req" aria-hidden="true">*</span>
          </Label>
          <Input
            id="profile-full-name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            error={errors.full_name || undefined}
            autoComplete="name"
            required
          />
        </div>
        <div className="field">
          <Label htmlFor="profile-phone">Phone</Label>
          <Input
            id="profile-phone"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            error={errors.phone || undefined}
            autoComplete="tel"
            inputMode="tel"
          />
        </div>
      </div>
      <Button type="submit" disabled={saving}>
        {saving ? 'Saving…' : 'Save basic info'}
      </Button>
    </form>
  )
}

function ProfessionalCard({
  profile,
  skills,
}: {
  profile: EmployeeProfile
  skills: Skill[]
}) {
  const toast = useToast()
  const queryClient = useQueryClient()
  const [headline, setHeadline] = useState(profile.headline ?? '')
  const [summary, setSummary] = useState(profile.summary ?? '')
  const [city, setCity] = useState(profile.city ?? '')
  const [country, setCountry] = useState(profile.country ?? '')
  const [experienceMonths, setExperienceMonths] = useState(
    profile.experience_months === null ? '' : String(profile.experience_months),
  )
  const [salaryRupees, setSalaryRupees] = useState(
    profile.expected_salary_paise === null ? '' : String(profile.expected_salary_paise / 100),
  )
  const [jobStatus, setJobStatus] = useState(profile.job_status || 'looking')
  const [selectedSkills, setSelectedSkills] = useState<number[]>(profile.skills ?? [])
  const [errors, setErrors] = useState<FieldErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  function toggleSkill(id: number, checked: boolean) {
    setSelectedSkills((prev) => (checked ? [...prev, id] : prev.filter((s) => s !== id)))
  }

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    setFormError(null)
    const parsed = professionalSchema.safeParse({
      headline,
      summary,
      city,
      country,
      experience_months: experienceMonths,
      salary_rupees: salaryRupees,
      job_status: jobStatus,
    })
    if (!parsed.success) {
      setErrors(issuesToFieldErrors(parsed.error))
      return
    }
    setErrors({})
    setSaving(true)
    try {
      await employeeApi.updateProfile({
        headline: parsed.data.headline,
        summary: parsed.data.summary,
        city: parsed.data.city,
        country: parsed.data.country,
        experience_months: parsed.data.experience_months === '' ? null : Number(parsed.data.experience_months),
        expected_salary_paise:
          parsed.data.salary_rupees === '' ? null : Math.round(Number(parsed.data.salary_rupees) * 100),
        job_status: parsed.data.job_status,
        skills: selectedSkills,
        visibility: profile.visibility,
      })
      toast('Professional profile saved.')
      await queryClient.invalidateQueries({ queryKey: ['employee', 'profile'] })
      await queryClient.invalidateQueries({ queryKey: ['employee', 'dashboard'] })
    } catch (err) {
      setErrors({
        headline: serverFieldError(err, 'headline') ?? '',
        summary: serverFieldError(err, 'summary') ?? '',
        city: serverFieldError(err, 'city') ?? '',
        country: serverFieldError(err, 'country') ?? '',
        experience_months: serverFieldError(err, 'experience_months') ?? '',
        salary_rupees: serverFieldError(err, 'expected_salary_paise') ?? '',
        job_status: serverFieldError(err, 'job_status') ?? '',
        skills: serverFieldError(err, 'skills') ?? '',
      })
      setFormError(errorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="card" onSubmit={onSubmit} noValidate>
      <div className="hd">
        <div>
          <h3>Professional profile</h3>
          <p className="sub">Shown to employers who purchase access to your profile.</p>
        </div>
      </div>
      {formError ? (
        <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
          <p>{formError}</p>
        </div>
      ) : null}

      <div className="field">
        <Label htmlFor="profile-headline">Headline</Label>
        <Input
          id="profile-headline"
          value={headline}
          onChange={(e) => setHeadline(e.target.value)}
          error={errors.headline || undefined}
          placeholder="e.g. Frontend developer with 3 years of React experience"
        />
      </div>

      <div className="field">
        <Label htmlFor="profile-summary">Summary</Label>
        <textarea
          id="profile-summary"
          className={`inp${errors.summary ? ' bad' : ''}`}
          value={summary}
          onChange={(e) => setSummary(e.target.value)}
          rows={5}
          aria-invalid={errors.summary ? true : undefined}
        />
        {errors.summary ? <p className="err" role="alert">{errors.summary}</p> : null}
      </div>

      <div className="frow">
        <div className="field">
          <Label htmlFor="profile-city">City</Label>
          <Input id="profile-city" value={city} onChange={(e) => setCity(e.target.value)} error={errors.city || undefined} autoComplete="address-level2" />
        </div>
        <div className="field">
          <Label htmlFor="profile-country">Country</Label>
          <Input id="profile-country" value={country} onChange={(e) => setCountry(e.target.value)} error={errors.country || undefined} autoComplete="country-name" />
        </div>
      </div>

      <div className="frow">
        <div className="field">
          <Label htmlFor="profile-experience">Experience (months)</Label>
          <Input
            id="profile-experience"
            type="number"
            min={0}
            step={1}
            inputMode="numeric"
            value={experienceMonths}
            onChange={(e) => setExperienceMonths(e.target.value)}
            error={errors.experience_months || undefined}
            placeholder="e.g. 36"
          />
        </div>
        <div className="field">
          <Label htmlFor="profile-salary">Expected salary (₹ per month, optional)</Label>
          <Input
            id="profile-salary"
            type="number"
            min={0}
            step="0.01"
            inputMode="decimal"
            value={salaryRupees}
            onChange={(e) => setSalaryRupees(e.target.value)}
            error={errors.salary_rupees || undefined}
            placeholder="e.g. 80000"
          />
          <p className="hint">Enter the amount in rupees. It is stored securely as paise.</p>
        </div>
      </div>

      <div className="field">
        <Label htmlFor="profile-job-status">Job status</Label>
        <select
          id="profile-job-status"
          className={`inp${errors.job_status ? ' bad' : ''}`}
          value={jobStatus}
          onChange={(e) => setJobStatus(e.target.value)}
          aria-invalid={errors.job_status ? true : undefined}
        >
          {JOB_STATUSES.map((s) => (
            <option key={s.value} value={s.value}>
              {s.label}
            </option>
          ))}
        </select>
        {errors.job_status ? <p className="err" role="alert">{errors.job_status}</p> : null}
      </div>

      <fieldset className="field" style={{ border: 0, margin: 0, padding: 0, marginBottom: 16 }}>
        <legend style={{ fontWeight: 700, marginBottom: 8 }}>Skills</legend>
        {skills.length === 0 ? (
          <p className="small mut">No skills are available to select yet.</p>
        ) : (
          <div
            style={{ maxHeight: 220, overflowY: 'auto', display: 'grid', gridTemplateColumns: 'repeat(auto-fill,minmax(180px,1fr))', gap: 8 }}
            role="group"
            aria-label="Available skills"
          >
            {skills.map((skill) => (
              <label key={skill.id} className="chk">
                <input
                  id={`skill-${skill.id}`}
                  name={`skill-${skill.id}`}
                  type="checkbox"
                  checked={selectedSkills.includes(skill.id)}
                  onChange={(e) => toggleSkill(skill.id, e.target.checked)}
                />
                <span>{skill.name}</span>
              </label>
            ))}
          </div>
        )}
        <p className="hint">{selectedSkills.length} selected. Skills matching your CV are confirmed during CV review.</p>
        {errors.skills ? <p className="err" role="alert">{errors.skills}</p> : null}
      </fieldset>

      <Button type="submit" disabled={saving}>
        {saving ? 'Saving…' : 'Save professional profile'}
      </Button>
    </form>
  )
}

const PICTURE_TYPES: Record<string, string> = {
  'image/jpeg': 'JPEG',
  'image/png': 'PNG',
  'image/webp': 'WebP',
}
const PICTURE_MAX_BYTES = 5 * 1024 * 1024

function PictureCard({ profile }: { profile: EmployeeProfile }) {
  const toast = useToast()
  const queryClient = useQueryClient()
  const [file, setFile] = useState<File | null>(null)
  const [fileError, setFileError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function invalidate() {
    await queryClient.invalidateQueries({ queryKey: ['employee', 'profile'] })
  }

  async function onUpload() {
    if (!file) return
    setFileError(null)
    const type = file.type === 'image/jpg' ? 'image/jpeg' : file.type
    if (!(type in PICTURE_TYPES)) {
      setFileError('Choose a JPEG, PNG, or WebP image.')
      return
    }
    if (file.size < 1 || file.size > PICTURE_MAX_BYTES) {
      setFileError('Image must be between 1 byte and 5 MB.')
      return
    }
    setBusy(true)
    try {
      await employeeApi.uploadProfilePicture(file)
      toast('Profile picture updated.')
      setFile(null)
      await invalidate()
    } catch (err) {
      setFileError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  async function onRemove() {
    setFileError(null)
    setBusy(true)
    try {
      await employeeApi.deleteProfilePicture()
      toast('Profile picture removed.')
      setFile(null)
      await invalidate()
    } catch (err) {
      setFileError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="card">
      <div className="hd">
        <div>
          <h3>Profile picture</h3>
          <p className="sub">JPEG, PNG, or WebP up to 5 MB.</p>
        </div>
      </div>
      {fileError ? (
        <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
          <p>{fileError}</p>
        </div>
      ) : null}
      <div className="row" style={{ alignItems: 'flex-start' }}>
        {profile.profile_picture_url ? (
          <img
            src={profile.profile_picture_url}
            alt="Your profile picture"
            style={{ width: 96, height: 96, objectFit: 'cover', borderRadius: 16, border: '1px solid var(--line-200)' }}
          />
        ) : (
          <div className="avatar" style={{ width: 96, height: 96, borderRadius: 16, fontSize: 28 }} aria-hidden="true">
            ?
          </div>
        )}
        <div style={{ flex: 1, minWidth: 220 }}>
          <div className="field">
            <Label htmlFor="profile-picture-input">Choose a new picture</Label>
            <Input
              id="profile-picture-input"
              type="file"
              accept="image/jpeg,image/png,image/webp"
              disabled={busy}
              onChange={(e) => {
                setFileError(null)
                setFile(e.target.files?.[0] ?? null)
              }}
            />
            {file ? <p className="hint">{file.name}</p> : null}
          </div>
          <div className="row">
            <Button type="button" onClick={onUpload} disabled={busy || !file}>
              {busy ? 'Working…' : 'Upload picture'}
            </Button>
            {profile.profile_picture_url ? (
              <Button type="button" variant="danger" onClick={onRemove} disabled={busy}>
                Remove picture
              </Button>
            ) : null}
          </div>
        </div>
      </div>
    </div>
  )
}

export default function Profile() {
  const meQ = useQuery({
    queryKey: ['employee', 'me-profile'],
    queryFn: () => authApi.meProfile(),
  })
  const profileQ = useQuery({
    queryKey: ['employee', 'profile'],
    queryFn: () => employeeApi.profile(),
  })
  const skillsQ = useQuery({
    queryKey: ['employee', 'catalog-skills'],
    queryFn: () => fetchAllPages<Skill>((page) => catalogApi.skills({ is_active: true, page, page_size: 50 })),
  })
  const categoriesQ = useQuery({
    queryKey: ['employee', 'catalog-categories'],
    queryFn: () => fetchAllPages<Category>((page) => catalogApi.categories({ is_active: true, page, page_size: 50 })),
  })

  if (meQ.isLoading || profileQ.isLoading) return <LoadingState label="Loading your profile" />
  const loadError = meQ.error ?? profileQ.error
  if (loadError || !meQ.data || !profileQ.data)
    return (
      <>
        <PageHead title="Profile" sub="Your account and professional profile details." />
        <ErrorState
          message={loadError ? errorMessage(loadError) : 'Your profile could not be loaded.'}
          onRetry={async () => {
            await meQ.refetch()
            await profileQ.refetch()
          }}
        />
      </>
    )

  const me = meQ.data
  const profile = profileQ.data
  const categories = categoriesQ.data ?? []
  const categoryName = categories.find((c) => c.id === profile.category)?.name ?? null
  const subcategoryName =
    categories.flatMap((c) => c.subcategories).find((s) => s.id === profile.subcategory)?.name ?? null

  return (
    <>
      <PageHead
        title="Profile"
        sub="Basic info, professional details, and picture. Category is set during CV review."
        acts={
          profile.confirmed_at ? <span className="badge b-ok">Confirmed</span> : <span className="badge b-warn">Draft</span>
        }
      />

      <div className="stack">
        <BasicInfoCard
          key={`basic-${String(me.id ?? '')}-${profile.profile_version}`}
          initial={{
            full_name: typeof me.full_name === 'string' ? me.full_name : '',
            phone: typeof me.phone === 'string' ? me.phone : '',
          }}
        />

        <div className="card">
          <div className="hd">
            <div>
              <h3>Category</h3>
              <p className="sub">Suggested from your CV and confirmed by you. This cannot be edited here.</p>
            </div>
          </div>
          {categoryName || subcategoryName ? (
            <div className="row">
              {categoryName ? <span className="chip">{categoryName}</span> : null}
              {subcategoryName ? <span className="chip neu">{subcategoryName}</span> : null}
            </div>
          ) : (
            <p className="small mut">Not classified yet. Upload a CV and confirm your profile to set a category.</p>
          )}
          <p style={{ marginTop: 12 }}>
            <Link to="/employee/review-confirm">Change via CV review</Link>
          </p>
        </div>

        <ProfessionalCard
          key={`prof-${profile.profile_version}-${profile.id}`}
          profile={profile}
          skills={skillsQ.data ?? []}
        />
        {skillsQ.isError ? (
          <div className="alert a-warn" role="alert">
            <p>Skills list could not be loaded. Your saved skills are kept — reload the page to select skills.</p>
          </div>
        ) : null}

        <PictureCard profile={profile} />
      </div>
    </>
  )
}
