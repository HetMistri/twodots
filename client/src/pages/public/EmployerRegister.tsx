import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { authApi } from '../../features/auth/api'
import { EmployerRegisterSchema } from '../../features/auth/schemas'
import { Input } from '../../components/ui/Input'
import { Button } from '../../components/ui/Button'
import { Label } from '../../components/ui/Label'

export default function EmployerRegister() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [companyName, setCompanyName] = useState('')
  const [terms, setTerms] = useState(false)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    const parsed = EmployerRegisterSchema.safeParse({ email, password, confirm, companyName, terms })
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? 'Invalid input')
      return
    }
    setLoading(true)
    try {
      await authApi.registerEmployer({ email, password, company_name: companyName })
      navigate('/otp-verify?purpose=register')
    } catch {
      setError('If an account exists with this email, you will receive a verification code.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ padding: 24, maxWidth: 400 }}>
      <h1>Employer Registration</h1>
      {error && <p role="alert" style={{ color: 'red' }}>{error}</p>}
      <form onSubmit={onSubmit}>
        <div><Label htmlFor="companyName">Company name</Label><Input id="companyName" value={companyName} onChange={(e) => setCompanyName(e.target.value)} /></div>
        <div><Label htmlFor="email">Email</Label><Input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
        <div><Label htmlFor="password">Password</Label><Input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} /></div>
        <div><Label htmlFor="confirm">Confirm password</Label><Input id="confirm" type="password" value={confirm} onChange={(e) => setConfirm(e.target.value)} /></div>
        <div><label><input type="checkbox" checked={terms} onChange={(e) => setTerms(e.target.checked)} /> I accept the terms</label></div>
        <Button type="submit" disabled={loading}>{loading ? 'Creating…' : 'Create account'}</Button>
      </form>
    </div>
  )
}