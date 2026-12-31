import { useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'
import { MoneyText } from '../../components/ui/MoneyText'
import {
  adminApi,
  ConfirmActions,
  errorMessage,
  formatDateTime,
  LockedBlock,
  Modal,
  PageHead,
  prettifyCodename,
  ToastView,
  useToast,
} from './shared'
import type { UserDetail } from './shared'

const ROLES = ['all', 'employee', 'employer', 'subadmin', 'superadmin'] as const
const BAN_REASONS = ['Abuse/spam', 'Fraudulent activity', 'Policy violation', 'Other'] as const

function isEmptyValue(v: unknown): boolean {
  return v === null || v === undefined || v === ''
}

function profileRows(detail: UserDetail): Array<[string, string]> {
  const skip = new Set([
    'id',
    'email',
    'full_name',
    'role',
    'is_active',
    'date_joined',
    'last_login',
    'group_ids',
    'direct_permission_ids',
    'available_permissions',
    'deletion_scheduled_at',
    'deletion_reason',
    'phone',
  ])
  const labels: Record<string, string> = {
    headline: 'Headline',
    summary: 'Summary',
    experience_months: 'Experience (months)',
    job_status: 'Job status',
    city: 'City',
    country: 'Country',
    company_name: 'Company',
    website: 'Website',
    industry: 'Industry',
    description: 'Description',
    contact_person: 'Contact person',
    contact_email: 'Contact email',
    phone_profile: 'Profile phone',
    address: 'Address',
  }
  const rows: Array<[string, string]> = []
  for (const [key, value] of Object.entries(detail)) {
    if (skip.has(key) || isEmptyValue(value)) continue
    if (key === 'expected_salary_paise') continue
    const label = labels[key] ?? prettifyCodename(key)
    rows.push([label, String(value)])
  }
  if (typeof detail.expected_salary_paise === 'number') {
    rows.push(['Expected salary', '']) // replaced below via special handling
    rows[rows.length - 1] = ['Expected salary', String(detail.expected_salary_paise)]
  }
  return rows
}

export default function Users() {
  const auth = useAuth()
  const qc = useQueryClient()
  const params = useParams()
  const routeId = params.id ? Number.parseInt(params.id, 10) : null
  const { toast, show, showError } = useToast()

  const isSuper = auth.hasRole('superadmin')
  const canView = auth.can('view_users')
  const canManageAccounts = auth.can('manage_users')
  const canManageAssignments = isSuper && canManageAccounts
  const canExport = auth.can('export_user_data')
  const canDeleteRequest = auth.can('request_user_deletion')
  const canViewAudit = auth.can('view_audit_logs')

  const [roleFilter, setRoleFilter] = useState<(typeof ROLES)[number]>('all')
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [selectedId, setSelectedId] = useState<number | null>(routeId)

  const [banOpen, setBanOpen] = useState(false)
  const [banReason, setBanReason] = useState<(typeof BAN_REASONS)[number]>('Policy violation')
  const [deletionOpen, setDeletionOpen] = useState(false)
  const [deletionReason, setDeletionReason] = useState('')
  const [activityPage, setActivityPage] = useState(1)
  const [groupSelection, setGroupSelection] = useState<number[]>([])
  const [permSelection, setPermSelection] = useState<number[]>([])

  useEffect(() => {
    if (routeId !== null && !Number.isNaN(routeId)) setSelectedId(routeId)
  }, [routeId])

  const listQ = useQuery({
    queryKey: ['admin', 'users', roleFilter, search],
    queryFn: () =>
      adminApi.users({
        role: roleFilter === 'all' ? undefined : roleFilter,
        search: search || undefined,
      }),
    enabled: canView,
  })

  const detailQ = useQuery({
    queryKey: ['admin', 'user-detail', selectedId],
    queryFn: () => adminApi.userDetail(selectedId as number),
    enabled: canView && selectedId !== null,
  })

  const groupsQ = useQuery({
    queryKey: ['admin', 'groups'],
    queryFn: () => adminApi.groups(),
    enabled: canManageAssignments && selectedId !== null,
  })

  const activityQ = useQuery({
    queryKey: ['admin', 'user-activity', selectedId, activityPage],
    queryFn: () => adminApi.userActivity(selectedId as number, activityPage),
    enabled: canView && canViewAudit && selectedId !== null,
  })

  useEffect(() => {
    if (detailQ.data) {
      setGroupSelection(detailQ.data.group_ids ?? [])
      setPermSelection(detailQ.data.direct_permission_ids ?? [])
      setActivityPage(1)
    }
  }, [detailQ.data])

  const invalidateUser = () => {
    void qc.invalidateQueries({ queryKey: ['admin', 'users'] })
    if (selectedId !== null) void qc.invalidateQueries({ queryKey: ['admin', 'user-detail', selectedId] })
    void qc.invalidateQueries({ queryKey: ['admin', 'user-activity', selectedId] })
  }

  const banMut = useMutation({
    mutationFn: () => adminApi.banUser(selectedId as number, { reason: banReason }),
    onSuccess: () => {
      show('User banned. They can no longer sign in.')
      setBanOpen(false)
      invalidateUser()
    },
    onError: (err) => showError(err),
  })

  const reactivateMut = useMutation({
    mutationFn: () => adminApi.reactivateUser(selectedId as number),
    onSuccess: () => {
      show('User reactivated.')
      invalidateUser()
    },
    onError: (err) => showError(err),
  })

  const exportMut = useMutation({
    mutationFn: () => adminApi.exportUserCsv(selectedId as number),
    onSuccess: () => show('User CSV download started.'),
    onError: (err) => showError(err),
  })

  const deletionMut = useMutation({
    mutationFn: () => adminApi.requestUserDeletion(selectedId as number, { reason: deletionReason.trim() || undefined }),
    onSuccess: () => {
      show('Deletion request created. The account has not been deleted yet.')
      setDeletionOpen(false)
      setDeletionReason('')
      invalidateUser()
    },
    onError: (err) => showError(err),
  })

  const groupsMut = useMutation({
    mutationFn: () => adminApi.setUserGroups(selectedId as number, { group_ids: groupSelection }),
    onSuccess: () => {
      show('Group assignment saved.')
      invalidateUser()
    },
    onError: (err) => showError(err),
  })

  const permsMut = useMutation({
    mutationFn: () => adminApi.setUserPermissions(selectedId as number, { permission_ids: permSelection }),
    onSuccess: (data) => {
      show(`Direct permissions saved (${data.codenames.length} codenames).`)
      invalidateUser()
    },
    onError: (err) => showError(err),
  })

  const onSearch = (e: FormEvent) => {
    e.preventDefault()
    setSearch(searchInput.trim())
  }

  const detail = detailQ.data
  const actCount = activityQ.data?.count ?? 0
  const actTotalPages = Math.max(1, Math.ceil(actCount / 20))
  const ownId = auth.user ? Number.parseInt(String(auth.user.id), 10) : null

  const rows = useMemo(() => profileRows(detail ?? ({} as UserDetail)), [detail])

  return (
    <div className="page">
      <PageHead title="Users" sub="Search and manage accounts: ban or reactivate, export data, request deletion, and adjust groups or direct permissions." />
      <ToastView toast={toast} />

      {!canView ? (
        <LockedBlock perm="view_users" />
      ) : (
        <>
          <form onSubmit={onSearch} className="card" style={{ marginBottom: 16 }}>
            <div className="row" style={{ alignItems: 'end' }}>
              <div className="field" style={{ minWidth: 200, marginBottom: 0 }}>
                <Label htmlFor="users-role">Role</Label>
                <select
                  id="users-role"
                  className="inp"
                  value={roleFilter}
                  onChange={(e) => setRoleFilter(e.target.value as (typeof ROLES)[number])}
                >
                  {ROLES.map((r) => (
                    <option key={r} value={r}>
                      {r === 'all' ? 'All roles' : prettifyCodename(r)}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field" style={{ flex: 1, minWidth: 220, marginBottom: 0 }}>
                <Label htmlFor="users-search">Search by email or name</Label>
                <Input
                  id="users-search"
                  value={searchInput}
                  onChange={(e) => setSearchInput(e.target.value)}
                  placeholder="Email or full name"
                />
              </div>
              <Button type="submit">Search</Button>
              {(roleFilter !== 'all' || search) && (
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => {
                    setRoleFilter('all')
                    setSearchInput('')
                    setSearch('')
                  }}
                >
                  Clear
                </Button>
              )}
            </div>
          </form>

          <div className="grid g32" style={{ alignItems: 'start' }}>
            <div>
              {listQ.isLoading ? (
                <LoadingState />
              ) : listQ.isError ? (
                <ErrorState message={errorMessage(listQ.error)} />
              ) : !listQ.data || listQ.data.length === 0 ? (
                <EmptyState />
              ) : (
                <div className="tblwrap">
                  <table>
                    <caption>Users</caption>
                    <thead>
                      <tr>
                        <th>Name</th>
                        <th>Email</th>
                        <th>Role</th>
                        <th>Status</th>
                        <th>Joined</th>
                        <th>Last login</th>
                      </tr>
                    </thead>
                    <tbody>
                      {listQ.data.map((u) => (
                        <tr
                          key={u.id}
                          onClick={() => setSelectedId(u.id)}
                          style={{ cursor: 'pointer', background: selectedId === u.id ? 'var(--brand-50)' : undefined }}
                        >
                          <td>{u.full_name || '—'}</td>
                          <td>{u.email}</td>
                          <td>
                            <span className="badge b-brand">{u.role}</span>
                          </td>
                          <td>
                            <span className={u.is_active ? 'badge b-ok' : 'badge b-err'}>{u.is_active ? 'Active' : 'Banned'}</span>
                          </td>
                          <td>{formatDateTime(u.date_joined)}</td>
                          <td>{u.last_login ? formatDateTime(u.last_login) : 'Never'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>

            <div className="stack">
              {selectedId === null ? (
                <div className="card">
                  <h3>No user selected</h3>
                  <p className="small mut">Select a user from the list to view details and actions.</p>
                </div>
              ) : detailQ.isLoading ? (
                <LoadingState />
              ) : detailQ.isError ? (
                <ErrorState message={errorMessage(detailQ.error)} />
              ) : detail ? (
                <>
                  <div className="card">
                    <div className="hd">
                      <div>
                        <h3>{detail.full_name || detail.email}</h3>
                        <p className="sub">
                          {detail.email} · <span className="badge b-brand">{detail.role}</span>{' '}
                          <span className={detail.is_active ? 'badge b-ok' : 'badge b-err'}>
                            {detail.is_active ? 'Active' : 'Banned'}
                          </span>
                        </p>
                      </div>
                    </div>
                    <dl className="kv">
                      <dt>Joined</dt>
                      <dd>{formatDateTime(detail.date_joined)}</dd>
                      <dt>Last login</dt>
                      <dd>{detail.last_login ? formatDateTime(detail.last_login) : 'Never'}</dd>
                      {typeof detail.deletion_scheduled_at === 'string' && detail.deletion_scheduled_at ? (
                        <>
                          <dt>Deletion scheduled</dt>
                          <dd>{formatDateTime(detail.deletion_scheduled_at)}</dd>
                        </>
                      ) : null}
                      {detail.deletion_reason ? (
                        <>
                          <dt>Deletion reason</dt>
                          <dd>{detail.deletion_reason}</dd>
                        </>
                      ) : null}
                    </dl>
                    {rows.length > 0 ? (
                      <dl className="kv" style={{ marginTop: 12 }}>
                        {rows.map(([label, value]) =>
                          label === 'Expected salary' ? (
                            <span key={label} style={{ display: 'contents' }}>
                              <dt>{label}</dt>
                              <dd>
                                <MoneyText paise={Number(value) || 0} />
                              </dd>
                            </span>
                          ) : (
                            <span key={label} style={{ display: 'contents' }}>
                              <dt>{label}</dt>
                              <dd>{value}</dd>
                            </span>
                          ),
                        )}
                      </dl>
                    ) : (
                      <p className="small mut" style={{ marginTop: 10 }}>No additional profile fields on record.</p>
                    )}

                    <div className="div" />
                    <h4 style={{ marginBottom: 10 }}>Account actions</h4>
                    {ownId === detail.id ? (
                      <p className="small mut" style={{ marginBottom: 10 }}>You are signed in as this user, so self-ban is disabled.</p>
                    ) : null}
                    <div className="row">
                      {detail.is_active ? (
                        <Button
                          variant="danger"
                          onClick={() => setBanOpen(true)}
                          disabled={!canManageAccounts || ownId === detail.id}
                          title={!canManageAccounts ? 'Requires manage_users permission' : undefined}
                        >
                          Ban user
                        </Button>
                      ) : (
                        <Button
                          onClick={() => reactivateMut.mutate()}
                          disabled={!canManageAccounts || reactivateMut.isPending}
                          title={!canManageAccounts ? 'Requires manage_users permission' : undefined}
                        >
                          {reactivateMut.isPending ? 'Working…' : 'Reactivate'}
                        </Button>
                      )}
                      <Button
                        variant="secondary"
                        onClick={() => exportMut.mutate()}
                        disabled={!canExport || exportMut.isPending}
                        title={!canExport ? 'Requires export_user_data permission' : undefined}
                      >
                        {exportMut.isPending ? 'Preparing…' : 'Export CSV'}
                      </Button>
                      <Button
                        variant="ghost"
                        onClick={() => setDeletionOpen(true)}
                        disabled={!canDeleteRequest}
                        title={!canDeleteRequest ? 'Requires request_user_deletion permission' : undefined}
                      >
                        Request deletion
                      </Button>
                    </div>
                    {!canManageAccounts ? <p className="hint small" style={{ marginTop: 8 }}>Ban and reactivate require <span className="pcode">manage_users</span>.</p> : null}
                    {!canManageAssignments ? <p className="hint small" style={{ marginTop: 8 }}>Group assignment and direct permission changes are reserved for superadmins.</p> : null}
                    {!canExport ? <p className="hint small" style={{ marginTop: 8 }}>Export requires <span className="pcode">export_user_data</span>.</p> : null}
                  </div>

                  <div className="card">
                    <h3>Groups</h3>
                    <p className="small mut">Groups grant shared permission sets. Saving replaces the current assignment.</p>
                    {!canManageAssignments ? (
                      <p className="small mut" style={{ marginTop: 10 }}>Group assignments are visible to superadmins only.</p>
                    ) : groupsQ.isLoading ? (
                      <LoadingState />
                    ) : groupsQ.isError ? (
                      <ErrorState message={errorMessage(groupsQ.error)} />
                    ) : (groupsQ.data ?? []).length === 0 ? (
                      <p className="small" style={{ marginTop: 10 }}>No permission groups exist yet.</p>
                    ) : (
                      <>
                        <div className="stack" style={{ marginTop: 12, gap: 8 }}>
                          {(groupsQ.data ?? []).map((g) => (
                            <label key={g.id} className="chk">
                              <input
                                id={`group-${g.id}`}
                                name={`group-${g.id}`}
                                type="checkbox"
                                checked={groupSelection.includes(g.id)}
                                disabled={!canManageAssignments}
                                onChange={(e) =>
                                  setGroupSelection((prev) =>
                                    e.target.checked ? [...prev, g.id] : prev.filter((x) => x !== g.id),
                                  )
                                }
                              />
                              <span>
                                <b>{g.name}</b> <span className="mut small">({g.codenames.length} permissions)</span>
                              </span>
                            </label>
                          ))}
                        </div>
                        <Button
                          style={{ marginTop: 14 }}
                          onClick={() => groupsMut.mutate()}
                          disabled={!canManageAssignments || groupsMut.isPending}
                          title={!canManageAssignments ? 'Group assignment is reserved for superadmins' : undefined}
                        >
                          {groupsMut.isPending ? 'Saving…' : 'Save group assignment'}
                        </Button>
                      </>
                    )}
                  </div>

                  <div className="card">
                    <h3>Direct permissions</h3>
                    <p className="small mut">Individual grants on top of groups. Saving replaces the current direct set.</p>
                    {detail.role === 'superadmin' || detail.role === 'subadmin' ? (
                      <div className="alert a-warn" style={{ marginTop: 12 }}>
                        <span>
                          Caution: this account is a <b>{detail.role}</b>. Direct permission changes can widen
                          sensitive access. Review carefully before saving.
                        </span>
                      </div>
                    ) : null}
                    <div className="stack" style={{ marginTop: 12, gap: 8, maxHeight: 320, overflowY: 'auto' }}>
                      {(detail.available_permissions ?? []).map((p) => (
                        <label key={p.id} className="chk">
                          <input
                            id={`perm-${p.id}`}
                            name={`perm-${p.id}`}
                            type="checkbox"
                            checked={permSelection.includes(p.id)}
                            disabled={!canManageAssignments}
                            onChange={(e) =>
                              setPermSelection((prev) =>
                                e.target.checked ? [...prev, p.id] : prev.filter((x) => x !== p.id),
                              )
                            }
                          />
                          <span>
                            <b>{prettifyCodename(p.codename)}</b>{' '}
                            <span className="pcode">{p.codename}</span>
                            <span className="small mut" style={{ display: 'block' }}>{p.description}</span>
                          </span>
                        </label>
                      ))}
                    </div>
                    <Button
                      style={{ marginTop: 14 }}
                      onClick={() => permsMut.mutate()}
                      disabled={!canManageAssignments || permsMut.isPending}
                      title={!canManageAssignments ? 'Direct permission changes are reserved for superadmins' : undefined}
                    >
                      {permsMut.isPending ? 'Saving…' : 'Save direct permissions'}
                    </Button>
                    {isSuper ? <p className="hint small" style={{ marginTop: 8 }}>Superadmins hold every permission; direct grants mainly document exceptions for other accounts.</p> : null}
                  </div>

                  <div className="card">
                    <h3>Activity</h3>
                    <p className="small mut">Audit entries where this user was the actor.</p>
                    {!canViewAudit ? (
                      <p className="small mut" style={{ marginTop: 10 }}>Requires <span className="pcode">view_audit_logs</span> to view activity.</p>
                    ) : activityQ.isLoading ? (
                      <LoadingState />
                    ) : activityQ.isError ? (
                      <ErrorState message={errorMessage(activityQ.error)} />
                    ) : (activityQ.data?.results ?? []).length === 0 ? (
                      <p className="small" style={{ marginTop: 10 }}>No activity recorded for this user yet.</p>
                    ) : (
                      <>
                        <div className="stack" style={{ marginTop: 12, gap: 10 }}>
                          {(activityQ.data?.results ?? []).map((row) => (
                            <div key={row.id} className="row" style={{ justifyContent: 'space-between' }}>
                              <span>
                                <span className="pcode">{row.action_code}</span>{' '}
                                <span className="small mut">
                                  {row.target_type}
                                  {row.target_id !== null && row.target_id !== '' ? `#${row.target_id}` : ''}
                                </span>
                              </span>
                              <span className="small mut">{formatDateTime(row.created_at)}</span>
                            </div>
                          ))}
                        </div>
                        <div className="spread" style={{ marginTop: 14 }}>
                          <p className="small mut">
                            Page {activityPage} of {actTotalPages} · {actCount} entries
                          </p>
                          <div className="row">
                            <Button variant="secondary" disabled={activityPage <= 1 || activityQ.isFetching} onClick={() => setActivityPage((p) => Math.max(1, p - 1))}>
                              Previous
                            </Button>
                            <Button variant="secondary" disabled={activityPage >= actTotalPages || activityQ.isFetching} onClick={() => setActivityPage((p) => p + 1)}>
                              Next
                            </Button>
                          </div>
                        </div>
                      </>
                    )}
                  </div>
                </>
              ) : null}
            </div>
          </div>
        </>
      )}

      <Modal title="Ban user" open={banOpen} onClose={() => setBanOpen(false)}>
        <p className="small">
          Banning disables sign-in for <b>{detail?.email ?? 'this user'}</b>. Existing sessions are invalidated.
        </p>
        <div className="field" style={{ marginTop: 14 }}>
          <Label htmlFor="ban-reason">Reason</Label>
          <select id="ban-reason" className="inp" value={banReason} onChange={(e) => setBanReason(e.target.value as (typeof BAN_REASONS)[number])}>
            {BAN_REASONS.map((r) => (
              <option key={r} value={r}>{r}</option>
            ))}
          </select>
        </div>
        <ul className="small" style={{ marginLeft: 18, marginTop: 8 }}>
          <li>The user can no longer sign in or use the API.</li>
          <li>The ban and reason are recorded in the audit log.</li>
          <li>You can reactivate the account later from this page.</li>
        </ul>
        <ConfirmActions
          onCancel={() => setBanOpen(false)}
          onConfirm={() => banMut.mutate()}
          confirmLabel="Ban user"
          danger
          pending={banMut.isPending}
        />
      </Modal>

      <Modal title="Request user deletion" open={deletionOpen} onClose={() => setDeletionOpen(false)}>
        <p className="small">
          This creates an audited deletion request for <b>{detail?.email ?? 'this user'}</b>. It does not delete
          the account immediately.
        </p>
        <div className="field" style={{ marginTop: 14 }}>
          <Label htmlFor="deletion-reason">Reason (optional)</Label>
          <textarea
            id="deletion-reason"
            className="inp"
            value={deletionReason}
            onChange={(e) => setDeletionReason(e.target.value)}
            placeholder="Why should this account be deleted?"
          />
        </div>
        <ConfirmActions
          onCancel={() => setDeletionOpen(false)}
          onConfirm={() => deletionMut.mutate()}
          confirmLabel="Submit deletion request"
          pending={deletionMut.isPending}
        />
      </Modal>
    </div>
  )
}
