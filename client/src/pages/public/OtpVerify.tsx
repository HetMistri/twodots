import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { otpApi } from '../../features/otp/api'
import type { OtpPurpose } from '../../features/otp/types'
import { OtpInput } from '../../components/ui/OtpInput'
import { Button } from '../../components/ui/Button'

export default function OtpVerify() {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const purpose = (params.get('purpose') as OtpPurpose) || 'register'
  const [code, setCode] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [cooldown, setCooldown] = useState(0)

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    if (code.length !== 6) {
      setError('Enter the 6-digit code')
      return
    }
    setLoading(true)
    try {
      await otpApi.verify(code, purpose)
      navigate('/')
    } catch {
      setError('Code expired or incorrect')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ padding: 24, maxWidth: 400 }}>
      <h1>Verify code</h1>
      <p>Check your email for a verification code.</p>
      {error && <p role="alert" style={{ color: 'red' }}>{error}</p>}
      <form onSubmit={onSubmit}>
        <OtpInput value={code} onChange={setCode} disabled={loading} />
        <div style={{ marginTop: 16 }}>
          <Button type="submit" disabled={loading || code.length !== 6}>{loading ? 'Verifying…' : 'Verify'}</Button>
        </div>
      </form>
      <p>
        <button disabled={cooldown > 0} onClick={() => setCooldown(30)}>
          {cooldown > 0 ? `Resend in ${cooldown}s` : 'Resend code'}
        </button>
      </p>
    </div>
  )
}