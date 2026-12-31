import { useEffect, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'
import {
  adminApi,
  ConfirmActions,
  errorMessage,
  LockedBlock,
  Modal,
  PageHead,
  PERMISSION_CATALOGUE,
  prettifyCodename,
  ToastView,
  useToast,
} from './shared'
import type { AvailablePermission } from './shared'

const RISKY = new Set(['manage_users', 'manage_subadmins', 'manage_permission_groups', 'request_user_deletion', 'export_user_data'])

function groupByPrefix(codenames: string[]): Array<[string, string[]]> {
  const map = new Map<string, string[]>()
  for (const c of codenames) {
    const prefix = c.split('_')[0] ?? 'other'
    const list = map.get(prefix) ?? []
    list.push(c)
    map.set(prefix, list)
  }
  return [...map.entries()].sort((a, b) => a[0].localeCompare(b[0]))
}

export default function Groups() {
  const auth = useAuth()
  const qc = useQueryClient()
  const { toast, show, showError } = useToast()
  const isSuperadmin = auth.hasRole('superadmin')
  const canManage = isSuperadmin && auth.can('manage_permission_groups')

  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [editName, setEditName] = useState('')
  const [editCodenames, setEditCodenames] = useState<string[]>([])
  const [createName, setCreateName] = useState('')
  const [createCodenames, setCreateCodenames] = useState<string[]>([])
  const [deleteOpen, setDeleteOpen] = useState(false)

  const listQ = useQuery({
    queryKey: ['admin', 'groups'],
    queryFn: () => adminApi.groups(),
    enabled: canManage,
  })

  // Preferred catalogue source: available_permissions on the signed-in user's detail.
  const myId = auth.user ? Number.parseInt(String(auth.user.id), 10) : null
  const catalogueQ = useQuery({
    queryKey: ['admin', 'my-available-permissions', myId],
    queryFn: () => adminApi.userDetail(myId as number),
    enabled: canManage && myId !== null && !Number.isNaN(myId),
    retry: false,
  })

  const catalogue: AvailablePermission[] = useMemo(() => {
    const fromDetail = catalogueQ.data?.available_permissions
    if (fromDetail && fromDetail.length > 0) return fromDetail
    return PERMISSION_CATALOGUE.map((c) => ({ id: 0, codename: c, description: prettifyCodename(c) }))
  }, [catalogueQ.data])

  const selected = useMemo(
    () => (listQ.data ?? []).find((g) => g.id === selectedId) ?? null,
    [listQ.data, selectedId],
  )

  useEffect(() => {
    if (selected) {
      setEditName(selected.name)
      setEditCodenames(selected.codenames ?? [])
    }
  }, [selected])

  const invalidate = () => {
    void qc.invalidateQueries({ queryKey: ['admin', 'groups'] })
    void qc.invalidateQueries({ queryKey: ['admin', 'subadmins'] })
  }

  const saveMut = useMutation({
    mutationFn: () =>
      adminApi.updateGroup(selectedId as number, { name: editName.trim(), codenames: editCodenames }),
    onSuccess: () => {
      show('Group saved.')
      invalidate()
    },
    onError: (err) => showError(err),
  })

  const createMut = useMutation({
    mutationFn: () => adminApi.createGroup({ name: createName.trim(), codenames: createCodenames }),
    onSuccess: (data) => {
      show(`Group “${data.name}” created with no members. Assign it to subadmins from the Subadmins page.`)
      setCreateName('')
      setCreateCodenames([])
      setSelectedId(data.id)
      invalidate()
    },
    onError: (err) => showError(err),
  })

  const deleteMut = useMutation({
    mutationFn: () => adminApi.deleteGroup(selectedId as number),
    onSuccess: () => {
      show('Group deleted.')
      setDeleteOpen(false)
      setSelectedId(null)
      invalidate()
    },
    onError: (err) => showError(err),
  })

  const toggleEdit = (codename: string, checked: boolean) =>
    setEditCodenames((prev) => (checked ? [...prev, codename] : prev.filter((c) => c !== codename)))
  const toggleCreate = (codename: string, checked: boolean) =>
    setCreateCodenames((prev) => (checked ? [...prev, codename] : prev.filter((c) => c !== codename)))

  const renderChecklist = (
    checked: string[],
    onToggle: (codename: string, checked: boolean) => void,
    prefix: string,
  ) => {
    const byCode = new Map(catalogue.map((p) => [p.codename, p]))
    return groupByPrefix(catalogue.map((p) => p.codename)).map(([group, codes]) => (
      <details key={`${prefix}-${group}`} className="perm-sec" open>
        <summary>
          <span style={{ textTransform: 'capitalize', fontWeight: 700 }}>{group}</span>
          <span className="mut small">{codes.length} permissions</span>
        </summary>
        <div className="perm-body">
          {codes.map((code) => {
            const perm = byCode.get(code)
            const risk = RISKY.has(code) ? (code === 'manage_permission_groups' || code === 'manage_users' ? 'risk-high' : 'risk-sens') : ''
            return (
              <label key={code} className={`perm-row ${risk}`}>
                <input
                  id={`${prefix}-perm-${code}`}
                  name={`${prefix}-perm-${code}`}
                  type="checkbox"
                  checked={checked.includes(code)}
                  onChange={(e) => onToggle(code, e.target.checked)}
                />
                <span>
                  <span className="plabel">
                    {prettifyCodename(code)} <span className="pcode">{code}</span>
                  </span>
                  <span className="pdesc" style={{ display: 'block' }}>{perm?.description ?? prettifyCodename(code)}</span>
                </span>
              </label>
            )
          })}
        </div>
      </details>
    ))
  }

  const onCreate = (e: FormEvent) => {
    e.preventDefault()
    if (!createName.trim()) {
      show('Enter a group name.', 'error')
      return
    }
    createMut.mutate()
  }

  return (
    <div className="page">
      <PageHead title="Permission groups" sub="Reusable permission bundles for subadmins. Groups start with no members until assigned." />
      <ToastView toast={toast} />

      {!canManage ? (
        <LockedBlock perm="manage_permission_groups" message={isSuperadmin ? undefined : 'Permission group management is reserved for superadmins.'} />
      ) : listQ.isLoading ? (
        <LoadingState />
      ) : listQ.isError ? (
        <ErrorState message={errorMessage(listQ.error)} />
      ) : (
        <div className="grid g23" style={{ alignItems: 'start' }}>
          <div className="stack">
            {(listQ.data ?? []).length === 0 ? (
              <EmptyState />
            ) : (
              (listQ.data ?? []).map((g) => (
                <button
                  key={g.id}
                  type="button"
                  className="group-card"
                  aria-pressed={selectedId === g.id}
                  onClick={() => setSelectedId(g.id)}
                >
                  <b>{g.name}</b>
                  <span className="small mut" style={{ display: 'block', marginTop: 4 }}>
                    {g.codenames.length} permission{g.codenames.length === 1 ? '' : 's'}
                  </span>
                </button>
              ))
            )}

            <div className="card">
              <h3>Create group</h3>
              <p className="small mut">New groups start with no members.</p>
              <form onSubmit={onCreate} style={{ marginTop: 12 }}>
                <div className="field">
                  <Label htmlFor="group-new-name">Group name</Label>
                  <Input id="group-new-name" value={createName} onChange={(e) => setCreateName(e.target.value)} placeholder="e.g. Support agents" />
                </div>
                <div style={{ maxHeight: 360, overflowY: 'auto' }}>
                  {renderChecklist(createCodenames, toggleCreate, 'create')}
                </div>
                <Button type="submit" disabled={createMut.isPending} className="w" style={{ marginTop: 12 }}>
                  {createMut.isPending ? 'Creating…' : 'Create group'}
                </Button>
              </form>
            </div>
          </div>

          <div>
            {!selected ? (
              <div className="card">
                <h3>No group selected</h3>
                <p className="small mut">Choose a group to edit its name and permissions, or create a new one.</p>
              </div>
            ) : (
              <div className="card">
                <div className="hd">
                  <div>
                    <h3>Edit group</h3>
                    <p className="sub">Saving replaces this group&apos;s permission set.</p>
                  </div>
                  <div className="right">
                    <Button variant="danger" className="sm" onClick={() => setDeleteOpen(true)}>Delete group</Button>
                  </div>
                </div>
                <div className="field">
                  <Label htmlFor="group-edit-name">Group name</Label>
                  <Input id="group-edit-name" value={editName} onChange={(e) => setEditName(e.target.value)} />
                </div>
                <div style={{ maxHeight: 520, overflowY: 'auto' }}>
                  {renderChecklist(editCodenames, toggleEdit, 'edit')}
                </div>
                <div className="row" style={{ justifyContent: 'flex-end', marginTop: 14 }}>
                  <Button disabled={saveMut.isPending || !editName.trim()} onClick={() => saveMut.mutate()}>
                    {saveMut.isPending ? 'Saving…' : 'Save group'}
                  </Button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      <Modal title="Delete permission group" open={deleteOpen} onClose={() => setDeleteOpen(false)}>
        <p className="small">
          Delete <b>{selected?.name ?? 'this group'}</b>? Members will lose the permissions this group grants.
          This cannot be undone.
        </p>
        <ConfirmActions
          onCancel={() => setDeleteOpen(false)}
          onConfirm={() => deleteMut.mutate()}
          confirmLabel="Delete group"
          danger
          pending={deleteMut.isPending}
        />
      </Modal>
    </div>
  )
}
