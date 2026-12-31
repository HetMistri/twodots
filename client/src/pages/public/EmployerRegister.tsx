import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { z } from 'zod'
import { errorMessage, firstFieldError } from '../../lib/api/errors'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { authFlow, isNetworkError, throttleMessage, zodFieldErrors } from './_authFlow'

function isValidOptionalUrl(value: string): boolean {
  if (!value) return true
  try {
    const url = new URL(value)
    return url.protocol === 'http:' || url.protocol === 'https:'
  } catch {
    return false
  }
}

const EmployerRegisterSchema = z
  .object({
    full_name: z.string().trim().min(1, 'Full name is required'),
    email: z.string().trim().email('Enter a valid email address'),
    password: z.string().min(8, 'Password must be at least 8 characters'),
    password2: z.string().min(1, 'Please confirm your password'),
    accept_terms: z.literal(true, { error: 'You must accept the terms to continue' }),
    company_name: z.string().trim().min(1, 'Company name is required'),
    website: z
      .string()
      .trim()
      .refine(isValidOptionalUrl, { message: 'Enter a valid website (starting with http:// or https://)' }),
    address: z.string().trim(),
    phone: z.string().trim(),
    contact_email: z
      .string()
      .trim()
      .refine((v) => !v || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v), {
        message: 'Enter a valid contact email address',
      }),
  })
  .refine((d) => d.password === d.password2, {
    message: 'Passwords do not match',
    path: ['password2'],
  })

const SERVER_FIELDS = [
  'full_name',
  'email',
  'password',
  'password2',
  'accept_terms',
  'company_name',
  'website',
  'address',
  'phone',
  'contact_email',
]

const SERVER_FIELD_ALIASES: Record<string, string> = {
  terms: 'accept_terms',
}

export default function EmployerRegister() {
  const navigate = useNavigate()
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [password2, setPassword2] = useState('')
  const [acceptTerms, setAcceptTerms] = useState(false)
  const [companyName, setCompanyName] = useState('')
  const [website, setWebsite] = useState('')
  const [address, setAddress] = useState('')
  const [phone, setPhone] = useState('')
  const [contactEmail, setContactEmail] = useState('')
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})
  const [formError, setFormError] = useState('')
  const [loading, setLoading] = useState(false)

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setFormError('')
    setFieldErrors({})

    const parsed = EmployerRegisterSchema.safeParse({
      full_name: fullName,
      email,
      password,
      password2,
      accept_terms: acceptTerms,
      company_name: companyName,
      website,
      address,
      phone,
      contact_email: contactEmail,
    })
    if (!parsed.success) {
      setFieldErrors(zodFieldErrors(parsed.error))
      return
    }

    const payload = {
      full_name: parsed.data.full_name.trim(),
      email: parsed.data.email.trim(),
      password: parsed.data.password,
      password2: parsed.data.password2,
      accept_terms: parsed.data.accept_terms,
      company_name: parsed.data.company_name.trim(),
      website: parsed.data.website.trim(),
      address: parsed.data.address.trim(),
      phone: parsed.data.phone.trim(),
      contact_email: parsed.data.contact_email.trim(),
    }

    setLoading(true)
    try {
      await authFlow.registerEmployer(payload)
      navigate(`/otp-verify?purpose=registration&email=${encodeURIComponent(payload.email)}`, {
        state: {
          notice:
            'If an account exists for this email, a verification code is on its way. Check your inbox to continue.',
        },
      })
    } catch (err) {
      const throttled = throttleMessage(err)
      if (throttled) {
        setFormError(throttled)
        return
      }
      if (isNetworkError(err)) {
        setFormError('Unable to reach the server. Check your connection and try again.')
        return
      }
      const mapped: Record<string, string> = {}
      for (const serverField of [...SERVER_FIELDS, 'terms']) {
        const msg = firstFieldError(err, serverField)
        if (msg) mapped[SERVER_FIELD_ALIASES[serverField] ?? serverField] = msg
      }
      if (Object.keys(mapped).length > 0) {
        setFieldErrors(mapped)
      } else {
        setFormError(errorMessage(err))
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card">
      <h1>Create employer account</h1>
      <p className="mut small" style={{ marginBottom: 18 }}>
        Register directly — no payment or approval is needed to use your account. You only pay when
        you choose to purchase access to a candidate.
      </p>

      {formError ? (
        <div className="alert a-err" role="alert" style={{ marginBottom: 16 }}>
          <span>{formError}</span>
        </div>
      ) : null}

      <form noValidate onSubmit={onSubmit}>
        <div className="field">
          <Label htmlFor="empr-full-name">
            Full name <span className="req" aria-hidden="true">*</span>
          </Label>
          <Input
            id="empr-full-name"
            type="text"
            autoComplete="name"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            error={fieldErrors.full_name}
            aria-invalid={fieldErrors.full_name ? true : undefined}
            disabled={loading}
          />
        </div>

        <div className="field">
          <Label htmlFor="empr-company-name">
            Company name <span className="req" aria-hidden="true">*</span>
          </Label>
          <Input
            id="empr-company-name"
            type="text"
            autoComplete="organization"
            value={companyName}
            onChange={(e) => setCompanyName(e.target.value)}
            error={fieldErrors.company_name}
            aria-invalid={fieldErrors.company_name ? true : undefined}
            disabled={loading}
          />
        </div>

        <div className="field">
          <Label htmlFor="empr-email">
            Work email <span className="req" aria-hidden="true">*</span>
          </Label>
          <Input
            id="empr-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            error={fieldErrors.email}
            aria-invalid={fieldErrors.email ? true : undefined}
            disabled={loading}
          />
        </div>

        <div className="frow">
          <div className="field">
            <Label htmlFor="empr-password">
              Password <span className="req" aria-hidden="true">*</span>
            </Label>
            <Input
              id="empr-password"
              type="password"
              autoComplete="new-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              error={fieldErrors.password}
              aria-invalid={fieldErrors.password ? true : undefined}
              disabled={loading}
            />
          </div>
          <div className="field">
            <Label htmlFor="empr-password2">
              Confirm password <span className="req" aria-hidden="true">*</span>
            </Label>
            <Input
              id="empr-password2"
              type="password"
              autoComplete="new-password"
              value={password2}
              onChange={(e) => setPassword2(e.target.value)}
              error={fieldErrors.password2}
              aria-invalid={fieldErrors.password2 ? true : undefined}
              disabled={loading}
            />
          </div>
        </div>

        <div className="field">
          <Label htmlFor="empr-website">Website <span className="mut">(optional)</span></Label>
          <Input
            id="empr-website"
            type="url"
            value={website}
            onChange={(e) => setWebsite(e.target.value)}
            error={fieldErrors.website}
            aria-invalid={fieldErrors.website ? true : undefined}
            disabled={loading}
            placeholder="https://example.com"
          />
        </div>

        <div className="field">
          <Label htmlFor="empr-address">Address <span className="mut">(optional)</span></Label>
          <Input
            id="empr-address"
            type="text"
            autoComplete="street-address"
            value={address}
            onChange={(e) => setAddress(e.target.value)}
            error={fieldErrors.address}
            aria-invalid={fieldErrors.address ? true : undefined}
            disabled={loading}
          />
        </div>

        <div className="frow">
          <div className="field">
            <Label htmlFor="empr-phone">Phone <span className="mut">(optional)</span></Label>
            <Input
              id="empr-phone"
              type="tel"
              autoComplete="tel"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              error={fieldErrors.phone}
              aria-invalid={fieldErrors.phone ? true : undefined}
              disabled={loading}
            />
          </div>
          <div className="field">
            <Label htmlFor="empr-contact-email">Contact email <span className="mut">(optional)</span></Label>
            <Input
              id="empr-contact-email"
              type="email"
              value={contactEmail}
              onChange={(e) => setContactEmail(e.target.value)}
              error={fieldErrors.contact_email}
              aria-invalid={fieldErrors.contact_email ? true : undefined}
              disabled={loading}
            />
          </div>
        </div>

        <div className="field">
          <label className="chk" htmlFor="empr-accept-terms">
            <input
              id="empr-accept-terms"
              type="checkbox"
              checked={acceptTerms}
              onChange={(e) => setAcceptTerms(e.target.checked)}
              aria-invalid={fieldErrors.accept_terms ? true : undefined}
              aria-describedby={fieldErrors.accept_terms ? 'empr-accept-terms-error' : undefined}
              disabled={loading}
            />
            <span>
              I accept the <Link to="/terms">Terms of Service</Link> and{' '}
              <Link to="/privacy">Privacy Policy</Link>
              <span className="req" aria-hidden="true"> *</span>
            </span>
          </label>
          {fieldErrors.accept_terms ? (
            <span className="err" id="empr-accept-terms-error" role="alert">
              {fieldErrors.accept_terms}
            </span>
          ) : null}
        </div>

        <Button type="submit" variant="primary" loading={loading} disabled={loading} className="w">
          {loading ? 'Creating account…' : 'Create account'}
        </Button>
      </form>

      <p className="small mut" style={{ marginTop: 16 }}>
        Already have an account? <Link to="/login">Sign in</Link>
      </p>
    </div>
  )
}
