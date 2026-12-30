import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { authApi } from '../../features/auth/api'
import { LoginSchema } from '../../features/auth/schemas'
import { Input } from '../../components/ui/Input'
import { Button } from '../../components/ui/Button'
import { Label } from '../../components/ui/Label'

export default function Login() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const sessionExpired = new URLSearchParams(window.location.search).get('expired') === '1'

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    const parsed = LoginSchema.safeParse({ email, password })
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? 'Invalid input')
      return
    }
    setLoading(true)
    try {
      await authApi.login({ email, password })
      navigate('/employee')
    } catch {
      setError('Invalid email or password')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ padding: 24, maxWidth: 400 }}>
      <h1>Login</h1>
      {sessionExpired && <p role="alert">Your session expired. Please log in again.</p>}
      {error && <p role="alert" style={{ color: 'red' }}>{error}</p>}
      <form onSubmit={onSubmit}>
        <div>
          <Label htmlFor="email">Email</Label>
          <Input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div>
          <Label htmlFor="password">Password</Label>
          <Input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        <Button type="submit" disabled={loading}>{loading ? 'Signing in…' : 'Sign in'}</Button>
      </form>
      <p><a href="/forgot-password">Forgot password?</a></p>
    </div>
  )
}