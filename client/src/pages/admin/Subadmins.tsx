import { useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'
import {
  adminApi,
  errorMessage,
  FieldError,
  firstFieldError,
  LockedBlock,
  PageHead,
  ToastView,
  useToast,
} from './shared'

export default function Subadmins() {
  const auth = useAuth()
  const qc = useQueryClient()
  const { toast, show, showError } = useToast()
  const isSuperadmin = auth.hasRole('superadmin')
  const canManage = isSuperadmin && auth.can('manage_subadmins')

  const [email, setEmail] = useState('')
  const [fullName, setFullName] = useState('')
  const [password, setPassword] = useState('')
  const [createGroups, setCreateGroups] = useState<number[]>([])
  const [inviteEmail, setInviteEmail] = useState('')
  const [inviteName, setInviteName] = useState('')
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editGroups, setEditGroups] = useState<number[]>([])
  const [localError, setLocalError] = useState<string | null>(null)

  const listQ = useQuery({
    queryKey: ['admin', 'subadmins'],
    queryFn: () => adminApi.subadmins(),
    enabled: canManage,
  })
  const groupsQ = useQuery({
    queryKey: ['admin', 'groups'],
    queryFn: () => adminApi.groups(),
    enabled: canManage,
  })

  const groupNameById = useMemo(() => {
    const m = new Map<number, string>()
    for (const g of groupsQ.data ?? []) m.set(g.id, g.name)
    return m
  }, [groupsQ.data])

  const invalidate = () => {
    void qc.invalidateQueries({ queryKey: ['admin', 'subadmins'] })
    void qc.invalidateQueries({ queryKey: ['admin', 'users'] })
  }

  const createMut = useMutation({
    mutationFn: () =>
      adminApi.createSubadmin({
        email: email.trim(),
        full_name: fullName.trim(),
        password: password || undefined,
        group_ids: createGroups,
      }),
    onSuccess: () => {
      show('Subadmin created.')
      setEmail('')
      setFullName('')
      setPassword('')
      setCreateGroups([])
      invalidate()
    },
    onError: (err) => showError(err),
  })

  const inviteMut = useMutation({
    mutationFn: () => adminApi.inviteSubadmin({ email: inviteEmail.trim(), full_name: inviteName.trim() }),
    onSuccess: () => {
      show('Invite code emailed. If an invitation exists for this email, the activation code has been delivered.')
      setInviteEmail('')
      setInviteName('')
    },
    onError: (err) => showError(err),
  })

  const toggleMut = useMutation({
    mutationFn: (vars: { id: number; is_active: boolean }) =>
      adminApi.updateSubadmin(vars.id, { is_active: vars.is_active }),
    onSuccess: (_data, vars) => {
      show(vars.is_active ? 'Subadmin activated.' : 'Subadmin deactivated.')
      invalidate()
    },
    onError: (err) => showError(err),
  })

  const saveGroupsMut = useMutation({
    mutationFn: (id: number) => adminApi.updateSubadmin(id, { group_ids: editGroups }),
    onSuccess: () => {
      show('Subadmin groups saved.')
      setEditingId(null)
      invalidate()
    },
    onError: (err) => showError(err),
  })

  const onCreate = (e: FormEvent) => {
    e.preventDefault()
    setLocalError(null)
    if (!email.trim() || !fullName.trim()) {
      setLocalError('Email and full name are required.')
      return
    }
    createMut.mutate()
  }

  const onInvite = (e: FormEvent) => {
    e.preventDefault()
    if (!inviteEmail.trim() || !inviteName.trim()) {
      show('Email and full name are required for an invitation.', 'error')
      return
    }
    inviteMut.mutate()
  }

  return (
    <div className="page">
      <PageHead title="Subadmins" sub="Staff accounts with permission-group access. Create directly or invite by email code." />
      <ToastView toast={toast} />

      {!canManage ? (
        <LockedBlock perm="manage_subadmins" message={isSuperadmin ? undefined : 'Subadmin management is reserved for superadmins.'} />
      ) : (
        <>
          {listQ.isLoading ? (
            <LoadingState />
          ) : listQ.isError ? (
            <ErrorState message={errorMessage(listQ.error)} />
          ) : !listQ.data || listQ.data.length === 0 ? (
            <EmptyState />
          ) : (
            <div className="tblwrap" style={{ marginBottom: 16 }}>
              <table>
                <caption>Subadmin accounts</caption>
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Email</th>
                    <th>Status</th>
                    <th>Groups</th>
                    <th>Permissions</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {listQ.data.map((s) => (
                    <tr key={s.id}>
                      <td>{s.full_name || '—'}</td>
                      <td>{s.email}</td>
                      <td>
                        <span className={s.is_active ? 'badge b-ok' : 'badge b-err'}>{s.is_active ? 'Active' : 'Inactive'}</span>
                      </td>
                      <td>{(s.group_ids ?? []).map((gid) => groupNameById.get(gid) ?? `#${gid}`).join(', ') || '—'}</td>
                      <td className="num">{s.codenames?.length ?? '—'}</td>
                      <td>
                        <div className="row">
                          <Button
                            variant="secondary"
                            className="sm"
                            disabled={toggleMut.isPending}
                            onClick={() => toggleMut.mutate({ id: s.id, is_active: !s.is_active })}
                          >
                            {s.is_active ? 'Deactivate' : 'Activate'}
                          </Button>
                          <Button
                            variant="ghost"
                            className="sm"
                            onClick={() => {
                              setEditingId(s.id)
                              setEditGroups(s.group_ids ?? [])
                            }}
                          >
                            Edit groups
                          </Button>
                        </div>
                        {editingId === s.id ? (
                          <div className="card" style={{ marginTop: 10, padding: 14 }}>
                            <p className="small"><b>Groups for {s.email}</b></p>
                            <div className="stack" style={{ marginTop: 10, gap: 6 }}>
                              {(groupsQ.data ?? []).map((g) => (
                                <label key={g.id} className="chk">
                                  <input
                                    type="checkbox"
                                    checked={editGroups.includes(g.id)}
                                    onChange={(e) =>
                                      setEditGroups((prev) =>
                                        e.target.checked ? [...prev, g.id] : prev.filter((x) => x !== g.id),
                                      )
                                    }
                                  />
                                  <span>{g.name}</span>
                                </label>
                              ))}
                            </div>
                            <div className="row" style={{ marginTop: 12 }}>
                              <Button className="sm" disabled={saveGroupsMut.isPending} onClick={() => saveGroupsMut.mutate(s.id)}>
                                {saveGroupsMut.isPending ? 'Saving…' : 'Save groups'}
                              </Button>
                              <Button variant="ghost" className="sm" onClick={() => setEditingId(null)}>Cancel</Button>
                            </div>
                          </div>
                        ) : null}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="grid g2" style={{ alignItems: 'start' }}>
            <div className="card">
              <h3>Create subadmin</h3>
              <p className="small mut">Leave the password blank to create the account without a usable password; the person can then be invited or reset.</p>
              <form onSubmit={onCreate} noValidate style={{ marginTop: 14 }}>
                <div className="field">
                  <Label htmlFor="sub-email">Email</Label>
                  <Input id="sub-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} error={Boolean(firstFieldError(createMut.error, 'email'))} />
                  <FieldError text={firstFieldError(createMut.error, 'email')} />
                </div>
                <div className="field">
                  <Label htmlFor="sub-name">Full name</Label>
                  <Input id="sub-name" value={fullName} onChange={(e) => setFullName(e.target.value)} />
                </div>
                <div className="field">
                  <Label htmlFor="sub-password">Password (optional)</Label>
                  <Input id="sub-password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" />
                  <p className="hint">Recommended: leave blank and use the email invitation flow instead.</p>
                </div>
                <div className="field">
                  <Label>Initial groups</Label>
                  {groupsQ.isLoading ? <p className="small mut">Loading groups…</p> : (groupsQ.data ?? []).length === 0 ? (
                    <p className="small mut">No groups yet — create groups first, then assign here.</p>
                  ) : (
                    <div className="stack" style={{ gap: 6 }}>
                      {(groupsQ.data ?? []).map((g) => (
                        <label key={g.id} className="chk">
                          <input
                            type="checkbox"
                            checked={createGroups.includes(g.id)}
                            onChange={(e) =>
                              setCreateGroups((prev) => (e.target.checked ? [...prev, g.id] : prev.filter((x) => x !== g.id)))
                            }
                          />
                          <span>{g.name} <span className="mut small">({g.codenames.length} permissions)</span></span>
                        </label>
                      ))}
                    </div>
                  )}
                </div>
                {localError ? <div className="alert a-err" role="alert" style={{ marginBottom: 12 }}><span>{localError}</span></div> : null}
                {createMut.isError ? <div className="alert a-err" role="alert" style={{ marginBottom: 12 }}><span>{errorMessage(createMut.error)}</span></div> : null}
                <Button type="submit" disabled={createMut.isPending} className="w">{createMut.isPending ? 'Creating…' : 'Create subadmin'}</Button>
              </form>
            </div>

            <div className="card">
              <h3>Invite by email</h3>
              <p className="small mut">Sends a 6-digit activation code by email. The invitee sets their own password when verifying.</p>
              <form onSubmit={onInvite} style={{ marginTop: 14 }}>
                <div className="field">
                  <Label htmlFor="invite-email">Email</Label>
                  <Input id="invite-email" type="email" value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} />
                </div>
                <div className="field">
                  <Label htmlFor="invite-name">Full name</Label>
                  <Input id="invite-name" value={inviteName} onChange={(e) => setInviteName(e.target.value)} />
                </div>
                <Button type="submit" variant="secondary" disabled={inviteMut.isPending} className="w">
                  {inviteMut.isPending ? 'Sending…' : 'Send invitation'}
                </Button>
              </form>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
