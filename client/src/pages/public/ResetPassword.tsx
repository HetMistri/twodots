import { useState } from 'react'
import { authApi } from '../../features/auth/api'
import { ResetPasswordSchema } from '../../features/auth/schemas'
import { Input } from '../../components/ui/Input'
import { Button } from '../../components/ui/Button'
import { Label } from '../../components/ui/Label'

export default function ResetPassword() {
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const token = new URLSearchParams(window.location.search).get('token') ?? ''

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    const parsed = ResetPasswordSchema.safeParse({ password, confirm })
    if (!parsed.success) {
      setError(parsed.error.issues[0]?.message ?? 'Invalid input')
      return
    }
    setLoading(true)
    try {
      await authApi.passwordResetConfirm({ token, password })
    } catch {
      setError('Reset failed or link expired')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ padding: 24, maxWidth: 400 }}>
      <h1>Reset password</h1>
      {error && <p role="alert" style={{ color: 'red' }}>{error}</p>}
      <form onSubmit={onSubmit}>
        <div><Label htmlFor="password">New password</Label><Input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} /></div>
        <div><Label htmlFor="confirm">Confirm password</Label><Input id="confirm" type="password" value={confirm} onChange={(e) => setConfirm(e.target.value)} /></div>
        <Button type="submit" disabled={loading}>{loading ? 'Resetting…' : 'Reset password'}</Button>
      </form>
    </div>
  )
}