import { useState } from 'react'
import { authApi } from '../../features/auth/api'
import { ForgotPasswordSchema } from '../../features/auth/schemas'
import { Input } from '../../components/ui/Input'
import { Button } from '../../components/ui/Button'
import { Label } from '../../components/ui/Label'

export default function ForgotPassword() {
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const parsed = ForgotPasswordSchema.safeParse({ email })
    if (!parsed.success) return
    setLoading(true)
    try {
      await authApi.passwordResetRequest({ email })
    } catch {
      // enumeration-safe: ignore
    } finally {
      setMessage('If an account exists, you will receive a reset link.')
      setLoading(false)
    }
  }

  return (
    <div style={{ padding: 24, maxWidth: 400 }}>
      <h1>Forgot password</h1>
      {message && <p role="status">{message}</p>}
      <form onSubmit={onSubmit}>
        <div><Label htmlFor="email">Email</Label><Input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
        <Button type="submit" disabled={loading}>{loading ? 'Sending…' : 'Send reset link'}</Button>
      </form>
    </div>
  )
}