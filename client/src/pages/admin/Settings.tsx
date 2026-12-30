import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { adminApi } from '../../features/admin/api'
import type { PlatformSettings } from '../../features/admin/types'
import { LoadingState, ErrorState } from '../../components/ui/StateViews'

export default function Settings() {
  const auth = useAuth()
  const qc = useQueryClient()
  const canManage = auth.can('manage_platform_settings')
  const [supportEmail, setSupportEmail] = useState('')

  const q = useQuery({ queryKey: ['admin', 'settings'], queryFn: adminApi.settings, enabled: canManage })
  const save = useMutation({
    mutationFn: (body: Partial<PlatformSettings>) => adminApi.updateSettings(body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin', 'settings'] }),
  })

  if (!canManage) {
    return (
      <div className="disabled-with-reason">
        <span className="lock">🔒</span>
        <p>Platform settings require manage_platform_settings — request from superadmin</p>
      </div>
    )
  }

  return (
    <div>
      <h1>Platform settings</h1>
      {q.isLoading ? <LoadingState /> : q.isError ? <ErrorState /> : (
        <form onSubmit={(e) => { e.preventDefault(); save.mutate({ support_email: supportEmail }) }}>
          <label>Support email
            <input value={supportEmail || (q.data?.support_email ?? '')} onChange={(e) => setSupportEmail(e.target.value)} />
          </label>
          <button type="submit" disabled={save.isPending}>Save</button>
        </form>
      )}
    </div>
  )
}