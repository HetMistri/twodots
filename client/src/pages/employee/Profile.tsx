import { useEffect, useState } from 'react'
import { employeeApi } from '../../features/employee/api'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'
import type { EmployeeProfile } from '../../features/employee/types'

export default function Profile() {
  const [profile, setProfile] = useState<EmployeeProfile | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  useEffect(() => {
    employeeApi.profile().then(setProfile).catch((e) => setErr(String(e))).finally(() => setLoading(false))
  }, [])
  if (loading) return <LoadingState />
  if (err || !profile) return <ErrorState message={err ?? 'No profile'} />
  return (
    <form
      onSubmit={async (e) => {
        e.preventDefault()
        setSaving(true)
        try { await employeeApi.updateProfile(profile) } catch (ex) { setErr(String(ex)) } finally { setSaving(false) }
      }}
    >
      <h1>Profile</h1>
      <input value={profile.full_name} onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} />
      <input value={profile.headline ?? ''} onChange={(e) => setProfile({ ...profile, headline: e.target.value })} />
      <textarea value={profile.summary ?? ''} onChange={(e) => setProfile({ ...profile, summary: e.target.value })} />
      <button type="submit" disabled={saving}>{saving ? 'Saving…' : 'Save'}</button>
    </form>
  )
}