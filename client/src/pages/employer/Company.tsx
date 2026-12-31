import { useEffect, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { z } from 'zod'
import { apiClient } from '../../lib/api/client'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { ErrorState, LoadingState } from '../../components/ui/StateViews'
import { ToastView, errorInfo, useLocalToast } from './shared'

/**
 * Writable keys verified against MeProfileSerializer (server):
 * full_name, phone (user level) and company_name, contact_person,
 * contact_email, phone_profile, address, website, industry, description
 * (employer profile). email/role are read-only.
 */
interface MeProfile {
  id?: number
  email?: string
  full_name?: string
  phone?: string
  role?: string
  company_name?: string
  contact_person?: string
  contact_email?: string
  phone_profile?: string
  address?: string
  website?: string
  industry?: string
  description?: string
}

const CompanySchema = z.object({
  company_name: z.string().max(255, 'Company name is too long'),
  contact_person: z.string().max(150, 'Contact person is too long'),
  contact_email: z.union([z.literal(''), z.string().email('Enter a valid contact email')]),
  phone_profile: z.string().max(20, 'Phone is too long'),
  address: z.string(),
  website: z.union([z.literal(''), z.string().url('Enter a valid website URL')]),
  industry: z.string().max(100, 'Industry is too long'),
  description: z.string(),
  full_name: z.string().min(1, 'Full name is required').max(150, 'Full name is too long'),
  phone: z.string().max(20, 'Phone is too long'),
})

type FormValues = z.infer<typeof CompanySchema>

function toForm(p: MeProfile): FormValues {
  return {
    company_name: p.company_name ?? '',
    contact_person: p.contact_person ?? '',
    contact_email: p.contact_email ?? '',
    phone_profile: p.phone_profile ?? '',
    address: p.address ?? '',
    website: p.website ?? '',
    industry: p.industry ?? '',
    description: p.description ?? '',
    full_name: p.full_name ?? '',
    phone: p.phone ?? '',
  }
}

const TEXTAREA_CLASS = 'inp'

export default function Company() {
  const qc = useQueryClient()
  const { toast, show, showError } = useLocalToast()
  const profileQ = useQuery({
    queryKey: ['me-profile'],
    queryFn: () => apiClient.get<MeProfile>('/v1/auth/me/profile'),
  })
  const [form, setForm] = useState<FormValues | null>(null)
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    if (profileQ.data && !form) setForm(toForm(profileQ.data))
  }, [profileQ.data, form])

  const set = (key: keyof FormValues, value: string) =>
    setForm((f) => (f ? { ...f, [key]: value } : f))

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form) return
    const parsed = CompanySchema.safeParse(form)
    if (!parsed.success) {
      const errs: Record<string, string> = {}
      for (const issue of parsed.error.issues) {
        const key = String(issue.path[0] ?? 'form')
        if (!errs[key]) errs[key] = issue.message
      }
      setFieldErrors(errs)
      return
    }
    setFieldErrors({})
    setSaving(true)
    try {
      const saved = await apiClient.patch<MeProfile>('/v1/auth/me/profile', parsed.data)
      setForm(toForm(saved))
      void qc.invalidateQueries({ queryKey: ['me-profile'] })
      show('Company profile saved')
    } catch (err) {
      const info = errorInfo(err)
      if (Object.keys(info.fields).length > 0) setFieldErrors(info.fields)
      else showError(err, 'Company profile could not be saved.')
    } finally {
      setSaving(false)
    }
  }

  if (profileQ.isLoading || !form) {
    if (profileQ.isError) {
      return (
        <div className="page">
          <h1>Company profile</h1>
          <ErrorState message="Your company profile could not be loaded." />
          <Button onClick={() => void profileQ.refetch()}>Retry</Button>
        </div>
      )
    }
    return <div className="page" aria-busy="true"><h1>Company profile</h1><LoadingState /></div>
  }

  const field = (
    key: keyof FormValues,
    label: string,
    opts: { type?: string; textarea?: boolean; hint?: string } = {},
  ) => (
    <div className="field">
      <Label htmlFor={`company-${key}`}>{label}</Label>
      {opts.textarea ? (
        <textarea
          id={`company-${key}`}
          className={TEXTAREA_CLASS}
          value={form[key]}
          aria-invalid={fieldErrors[key] ? true : undefined}
          aria-describedby={fieldErrors[key] ? `company-${key}-error` : undefined}
          onChange={(e) => set(key, e.target.value)}
        />
      ) : (
        <Input
          id={`company-${key}`}
          type={opts.type ?? 'text'}
          value={form[key]}
          aria-invalid={fieldErrors[key] ? true : undefined}
          aria-describedby={fieldErrors[key] ? `company-${key}-error` : undefined}
          onChange={(e) => set(key, e.target.value)}
        />
      )}
      {opts.hint && !fieldErrors[key] && <p className="small mut">{opts.hint}</p>}
      {fieldErrors[key] && (
        <p id={`company-${key}-error`} className="small b-err" role="alert">{fieldErrors[key]}</p>
      )}
    </div>
  )

  return (
    <div className="page">
      <ToastView toast={toast} />
      <div className="pagehead"><div><h1>Company profile</h1></div></div>

      <form onSubmit={onSubmit} noValidate>
        <div className="card" style={{ maxWidth: 820 }}>
          <div className="frow">{field('company_name', 'Company name')}{field('industry', 'Industry')}</div>
          <div className="frow">
            {field('contact_email', 'Work email', { type: 'email' })}
            {field('phone_profile', 'Phone')}
          </div>
          <div className="frow">
            {field('contact_person', 'Contact person')}
            {field('website', 'Website', { type: 'url', hint: 'Include https:// e.g. https://example.com' })}
          </div>
          {field('address', 'Address', { textarea: true })}
          {field('description', 'About (internal)', { textarea: true })}
          <Button type="submit" disabled={saving}>
            {saving ? 'Saving…' : 'Save changes'}
          </Button>
        </div>
        <div className="card" style={{ maxWidth: 820, marginTop: 16 }}>
          <h3>Account</h3>
          <div className="field">
            <Label htmlFor="company-email">Sign-in email</Label>
            <Input id="company-email" type="email" value={profileQ.data?.email ?? ''} readOnly aria-readonly="true" />
            <p className="small mut">Your sign-in email cannot be changed here.</p>
          </div>
          <div className="frow">{field('full_name', 'Full name')}{field('phone', 'Account phone')}</div>
        </div>
      </form>
    </div>
  )
}
