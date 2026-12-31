import { useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { useLocation } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../lib/auth/AuthContext'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { Label } from '../../components/ui/Label'
import { LoadingState, EmptyState, ErrorState } from '../../components/ui/StateViews'
import {
  catalogApi,
  ConfirmActions,
  errorMessage,
  FieldError,
  firstFieldError,
  LockedBlock,
  Modal,
  pageResults,
  PageHead,
  slugify,
  ToastView,
  useToast,
} from './shared'
import type { Category, Skill, Subcategory } from './shared'

type Tab = 'categories' | 'subcategories' | 'skills'

export default function Categories() {
  const auth = useAuth()
  const qc = useQueryClient()
  const location = useLocation()
  const { toast, show, showError } = useToast()
  const canManage = auth.can('manage_categories')

  const [tab, setTab] = useState<Tab>(location.pathname.includes('/skills') ? 'skills' : 'categories')
  const [showInactive, setShowInactive] = useState(false)
  const isActiveParam = showInactive ? 'false' : 'true'

  // Categories
  const catsQ = useQuery({
    queryKey: ['catalog', 'categories', isActiveParam],
    queryFn: () => catalogApi.categories({ is_active: isActiveParam }),
    enabled: canManage,
  })
  const subsQ = useQuery({
    queryKey: ['catalog', 'subcategories', isActiveParam],
    queryFn: () => catalogApi.subcategories({ is_active: isActiveParam }),
    enabled: canManage,
  })
  const skillsQ = useQuery({
    queryKey: ['catalog', 'skills', isActiveParam],
    queryFn: () => catalogApi.skills({ is_active: isActiveParam }),
    enabled: canManage,
  })
  // All active categories for the subcategory create select (independent of toggle).
  const allCatsQ = useQuery({
    queryKey: ['catalog', 'categories', 'true'],
    queryFn: () => catalogApi.categories({ is_active: 'true' }),
    enabled: canManage,
  })

  const categories = useMemo(() => pageResults<Category>(catsQ.data), [catsQ.data])
  const subcategories = useMemo(() => pageResults<Subcategory>(subsQ.data), [subsQ.data])
  const skills = useMemo(() => pageResults<Skill>(skillsQ.data), [skillsQ.data])
  const activeCategories = useMemo(() => pageResults<Category>(allCatsQ.data), [allCatsQ.data])
  const categoryNameById = useMemo(() => {
    const m = new Map<number, string>()
    for (const c of [...activeCategories, ...categories]) m.set(c.id, c.name)
    return m
  }, [activeCategories, categories])

  const invalidateCatalog = () => {
    void qc.invalidateQueries({ queryKey: ['catalog'] })
  }

  // --- create forms state ---
  const [catName, setCatName] = useState('')
  const [catSlug, setCatSlug] = useState('')
  const [catSlugTouched, setCatSlugTouched] = useState(false)
  const [subName, setSubName] = useState('')
  const [subSlug, setSubSlug] = useState('')
  const [subSlugTouched, setSubSlugTouched] = useState(false)
  const [subCategory, setSubCategory] = useState('')
  const [skillName, setSkillName] = useState('')
  const [skillSlug, setSkillSlug] = useState('')
  const [skillSlugTouched, setSkillSlugTouched] = useState(false)

  // --- edit state ---
  const [editingCat, setEditingCat] = useState<Category | null>(null)
  const [editCatName, setEditCatName] = useState('')
  const [editCatSlug, setEditCatSlug] = useState('')
  const [editingSub, setEditingSub] = useState<Subcategory | null>(null)
  const [editSubName, setEditSubName] = useState('')
  const [editSubCategory, setEditSubCategory] = useState('')
  const [editingSkill, setEditingSkill] = useState<Skill | null>(null)
  const [editSkillName, setEditSkillName] = useState('')

  const [deactivateTarget, setDeactivateTarget] = useState<
    | { kind: 'category'; item: Category }
    | { kind: 'subcategory'; item: Subcategory }
    | { kind: 'skill'; item: Skill }
    | null
  >(null)

  const createCat = useMutation({
    mutationFn: () => catalogApi.createCategory({ name: catName.trim(), slug: catSlug.trim() }),
    onSuccess: () => {
      show('Category created.')
      setCatName('')
      setCatSlug('')
      setCatSlugTouched(false)
      invalidateCatalog()
    },
    onError: (err) => showError(err),
  })
  const createSub = useMutation({
    mutationFn: () =>
      catalogApi.createSubcategory({
        name: subName.trim(),
        slug: subSlug.trim(),
        category: Number.parseInt(subCategory, 10),
      }),
    onSuccess: () => {
      show('Subcategory created.')
      setSubName('')
      setSubSlug('')
      setSubSlugTouched(false)
      setSubCategory('')
      invalidateCatalog()
    },
    onError: (err) => showError(err),
  })
  const createSkill = useMutation({
    mutationFn: () => catalogApi.createSkill({ name: skillName.trim(), slug: skillSlug.trim() }),
    onSuccess: () => {
      show('Skill created.')
      setSkillName('')
      setSkillSlug('')
      setSkillSlugTouched(false)
      invalidateCatalog()
    },
    onError: (err) => showError(err),
  })

  const updateCat = useMutation({
    mutationFn: (vars: { id: number; patch: { name?: string; slug?: string; is_active?: boolean } }) =>
      catalogApi.updateCategory(vars.id, vars.patch),
    onSuccess: () => {
      show('Category saved.')
      setEditingCat(null)
      invalidateCatalog()
    },
    onError: (err) => showError(err),
  })
  const updateSub = useMutation({
    mutationFn: (vars: { id: number; patch: { name?: string; category?: number; is_active?: boolean } }) =>
      catalogApi.updateSubcategory(vars.id, vars.patch),
    onSuccess: () => {
      show('Subcategory saved.')
      setEditingSub(null)
      invalidateCatalog()
    },
    onError: (err) => showError(err),
  })
  const updateSkill = useMutation({
    mutationFn: (vars: { id: number; patch: { name?: string; is_active?: boolean } }) =>
      catalogApi.updateSkill(vars.id, vars.patch),
    onSuccess: () => {
      show('Skill saved.')
      setEditingSkill(null)
      invalidateCatalog()
    },
    onError: (err) => showError(err),
  })

  const onCreateCat = (e: FormEvent) => {
    e.preventDefault()
    if (!catName.trim() || !catSlug.trim()) { show('Name and slug are required.', 'error'); return }
    createCat.mutate()
  }
  const onCreateSub = (e: FormEvent) => {
    e.preventDefault()
    if (!subName.trim() || !subSlug.trim() || !subCategory) { show('Name, slug and category are required.', 'error'); return }
    createSub.mutate()
  }
  const onCreateSkill = (e: FormEvent) => {
    e.preventDefault()
    if (!skillName.trim() || !skillSlug.trim()) { show('Name and slug are required.', 'error'); return }
    createSkill.mutate()
  }

  const disabledTitle = !canManage ? 'Requires manage_categories permission' : undefined

  const activeBadge = (active: boolean) => (
    <span className={active ? 'badge b-ok' : 'badge b-neu'}>{active ? 'Active' : 'Inactive'}</span>
  )

  const renderDeactivateModal = () => (
    <Modal
      title={deactivateTarget ? `Deactivate ${deactivateTarget.kind}` : ''}
      open={deactivateTarget !== null}
      onClose={() => setDeactivateTarget(null)}
    >
      <p className="small">
        Deactivate <b>{deactivateTarget?.item.name ?? ''}</b>? It will disappear from active catalog lists and
        discovery, but historical records are preserved. You can reactivate it later.
      </p>
      <ConfirmActions
        onCancel={() => setDeactivateTarget(null)}
        danger
        confirmLabel="Deactivate"
        pending={updateCat.isPending || updateSub.isPending || updateSkill.isPending}
        onConfirm={() => {
          if (!deactivateTarget) return
          if (deactivateTarget.kind === 'category') updateCat.mutate({ id: deactivateTarget.item.id, patch: { is_active: false } })
          if (deactivateTarget.kind === 'subcategory') updateSub.mutate({ id: deactivateTarget.item.id, patch: { is_active: false } })
          if (deactivateTarget.kind === 'skill') updateSkill.mutate({ id: deactivateTarget.item.id, patch: { is_active: false } })
          setDeactivateTarget(null)
        }}
      />
    </Modal>
  )

  if (!canManage) {
    return (
      <div className="page">
        <PageHead title="Categories & skills" sub="Manage categories, subcategories, and skills." />
        <ToastView toast={toast} />
        <LockedBlock perm="manage_categories" />
      </div>
    )
  }

  return (
    <div className="page">
      <PageHead
        title="Catalog"
        sub="Categories, subcategories and skills used for discovery and pricing. Deactivate instead of deleting — hard delete is not supported."
      />
      <ToastView toast={toast} />
      {!canManage ? <LockedBlock perm="manage_categories" /> : null}

      <div className="tabs" role="tablist" aria-label="Catalog">
        <button type="button" role="tab" aria-selected={tab === 'categories'} onClick={() => setTab('categories')}>Categories</button>
        <button type="button" role="tab" aria-selected={tab === 'subcategories'} onClick={() => setTab('subcategories')}>Subcategories</button>
        <button type="button" role="tab" aria-selected={tab === 'skills'} onClick={() => setTab('skills')}>Skills</button>
      </div>

      <label className="chk" style={{ marginBottom: 16 }}>
        <input id="cats-show-inactive" name="cats-show-inactive" type="checkbox" checked={showInactive} onChange={(e) => setShowInactive(e.target.checked)} />
        <span>Show inactive records only (to reactivate)</span>
      </label>

      {tab === 'categories' && (
        <div className="grid g23" style={{ alignItems: 'start' }}>
          <div>
            {catsQ.isLoading ? <LoadingState /> : catsQ.isError ? <ErrorState message={errorMessage(catsQ.error)} /> : categories.length === 0 ? (
              <EmptyState />
            ) : (
              <div className="tblwrap">
                <table>
                  <caption>Categories</caption>
                  <thead><tr><th>Name</th><th>Slug</th><th>Status</th><th>Subcategories</th><th>Actions</th></tr></thead>
                  <tbody>
                    {categories.map((c) => (
                      <tr key={c.id}>
                        <td>{c.name}</td>
                        <td><span className="pcode">{c.slug}</span></td>
                        <td>{activeBadge(c.is_active)}</td>
                        <td className="num">{c.subcategories?.length ?? 0}</td>
                        <td>
                          <div className="row">
                            <Button variant="ghost" className="sm" disabled={!canManage} title={disabledTitle} onClick={() => { setEditingCat(c); setEditCatName(c.name); setEditCatSlug(c.slug) }}>Edit</Button>
                            {c.is_active ? (
                              <Button variant="danger" className="sm" disabled={!canManage} title={disabledTitle} onClick={() => setDeactivateTarget({ kind: 'category', item: c })}>Deactivate</Button>
                            ) : (
                              <Button variant="secondary" className="sm" disabled={!canManage || updateCat.isPending} title={disabledTitle} onClick={() => updateCat.mutate({ id: c.id, patch: { is_active: true } })}>Reactivate</Button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {editingCat ? (
              <form className="card" style={{ marginTop: 16 }} onSubmit={(e) => { e.preventDefault(); updateCat.mutate({ id: editingCat.id, patch: { name: editCatName.trim(), slug: editCatSlug.trim() } }) }}>
                <h3>Edit category</h3>
                <div className="field" style={{ marginTop: 12 }}>
                  <Label htmlFor="edit-cat-name">Name</Label>
                  <Input id="edit-cat-name" value={editCatName} onChange={(e) => setEditCatName(e.target.value)} disabled={!canManage} />
                </div>
                <div className="field">
                  <Label htmlFor="edit-cat-slug">Slug</Label>
                  <Input id="edit-cat-slug" value={editCatSlug} onChange={(e) => setEditCatSlug(e.target.value)} disabled={!canManage} />
                  <p className="hint">Category slugs can be changed; avoid breaking existing links.</p>
                </div>
                <div className="row">
                  <Button type="submit" disabled={!canManage || updateCat.isPending}>{updateCat.isPending ? 'Saving…' : 'Save category'}</Button>
                  <Button variant="ghost" type="button" onClick={() => setEditingCat(null)}>Cancel</Button>
                </div>
                {updateCat.isError ? <p className="err" role="alert">{errorMessage(updateCat.error)}</p> : null}
              </form>
            ) : null}
          </div>
          <div className="card">
            <h3>Create category</h3>
            <form onSubmit={onCreateCat} noValidate style={{ marginTop: 12 }}>
              <div className="field">
                <Label htmlFor="cat-name">Name *</Label>
                <Input id="cat-name" value={catName} onChange={(e) => { setCatName(e.target.value); if (!catSlugTouched) setCatSlug(slugify(e.target.value)) }} disabled={!canManage} error={Boolean(firstFieldError(createCat.error, 'name'))} />
                <FieldError text={firstFieldError(createCat.error, 'name')} />
              </div>
              <div className="field">
                <Label htmlFor="cat-slug">Slug *</Label>
                <Input id="cat-slug" value={catSlug} onChange={(e) => { setCatSlug(e.target.value); setCatSlugTouched(true) }} disabled={!canManage} error={Boolean(firstFieldError(createCat.error, 'slug'))} />
                <p className="hint">Auto-suggested from the name; lowercase letters, numbers and hyphens.</p>
                <FieldError text={firstFieldError(createCat.error, 'slug')} />
              </div>
              {createCat.isError ? <div className="alert a-err" style={{ marginBottom: 12 }}><span>{errorMessage(createCat.error)}</span></div> : null}
              <Button type="submit" disabled={!canManage || createCat.isPending} title={disabledTitle} className="w">{createCat.isPending ? 'Creating…' : 'Create category'}</Button>
            </form>
          </div>
        </div>
      )}

      {tab === 'subcategories' && (
        <div className="grid g23" style={{ alignItems: 'start' }}>
          <div>
            {subsQ.isLoading ? <LoadingState /> : subsQ.isError ? <ErrorState message={errorMessage(subsQ.error)} /> : subcategories.length === 0 ? (
              <EmptyState />
            ) : (
              <div className="tblwrap">
                <table>
                  <caption>Subcategories</caption>
                  <thead><tr><th>Name</th><th>Slug</th><th>Category</th><th>Status</th><th>Actions</th></tr></thead>
                  <tbody>
                    {subcategories.map((s) => (
                      <tr key={s.id}>
                        <td>{s.name}</td>
                        <td><span className="pcode">{s.slug}</span></td>
                        <td>{categoryNameById.get(s.category) ?? `#${s.category}`}</td>
                        <td>{activeBadge(s.is_active)}</td>
                        <td>
                          <div className="row">
                            <Button variant="ghost" className="sm" disabled={!canManage} title={disabledTitle} onClick={() => { setEditingSub(s); setEditSubName(s.name); setEditSubCategory(String(s.category)) }}>Edit</Button>
                            {s.is_active ? (
                              <Button variant="danger" className="sm" disabled={!canManage} title={disabledTitle} onClick={() => setDeactivateTarget({ kind: 'subcategory', item: s })}>Deactivate</Button>
                            ) : (
                              <Button variant="secondary" className="sm" disabled={!canManage || updateSub.isPending} title={disabledTitle} onClick={() => updateSub.mutate({ id: s.id, patch: { is_active: true } })}>Reactivate</Button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {editingSub ? (
              <form className="card" style={{ marginTop: 16 }} onSubmit={(e) => { e.preventDefault(); updateSub.mutate({ id: editingSub.id, patch: { name: editSubName.trim(), category: Number.parseInt(editSubCategory, 10) } }) }}>
                <h3>Edit subcategory</h3>
                <div className="field" style={{ marginTop: 12 }}>
                  <Label htmlFor="edit-sub-name">Name</Label>
                  <Input id="edit-sub-name" value={editSubName} onChange={(e) => setEditSubName(e.target.value)} disabled={!canManage} />
                </div>
                <div className="field">
                  <Label htmlFor="edit-sub-cat">Category</Label>
                  <select id="edit-sub-cat" className="inp" value={editSubCategory} onChange={(e) => setEditSubCategory(e.target.value)} disabled={!canManage}>
                    {activeCategories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                  </select>
                </div>
                <p className="small mut">Slug <span className="pcode">{editingSub.slug}</span> is immutable after creation.</p>
                <div className="row" style={{ marginTop: 12 }}>
                  <Button type="submit" disabled={!canManage || updateSub.isPending}>{updateSub.isPending ? 'Saving…' : 'Save subcategory'}</Button>
                  <Button variant="ghost" type="button" onClick={() => setEditingSub(null)}>Cancel</Button>
                </div>
                {updateSub.isError ? <p className="err" role="alert">{errorMessage(updateSub.error)} Slug changes are rejected (409) — slugs are immutable.</p> : null}
              </form>
            ) : null}
          </div>
          <div className="card">
            <h3>Create subcategory</h3>
            <form onSubmit={onCreateSub} noValidate style={{ marginTop: 12 }}>
              <div className="field">
                <Label htmlFor="sub-create-name">Name *</Label>
                <Input id="sub-create-name" value={subName} onChange={(e) => { setSubName(e.target.value); if (!subSlugTouched) setSubSlug(slugify(e.target.value)) }} disabled={!canManage} />
              </div>
              <div className="field">
                <Label htmlFor="sub-create-slug">Slug *</Label>
                <Input id="sub-create-slug" value={subSlug} onChange={(e) => { setSubSlug(e.target.value); setSubSlugTouched(true) }} disabled={!canManage} />
                <p className="hint">Immutable after creation.</p>
              </div>
              <div className="field">
                <Label htmlFor="sub-create-cat">Parent category *</Label>
                <select id="sub-create-cat" className="inp" value={subCategory} onChange={(e) => setSubCategory(e.target.value)} disabled={!canManage}>
                  <option value="">Select a category</option>
                  {activeCategories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
                {activeCategories.length === 0 ? <p className="hint">No active categories yet — create one first.</p> : null}
              </div>
              {createSub.isError ? <div className="alert a-err" style={{ marginBottom: 12 }}><span>{errorMessage(createSub.error)}</span></div> : null}
              <Button type="submit" disabled={!canManage || createSub.isPending} title={disabledTitle} className="w">{createSub.isPending ? 'Creating…' : 'Create subcategory'}</Button>
            </form>
          </div>
        </div>
      )}

      {tab === 'skills' && (
        <div className="grid g23" style={{ alignItems: 'start' }}>
          <div>
            {skillsQ.isLoading ? <LoadingState /> : skillsQ.isError ? <ErrorState message={errorMessage(skillsQ.error)} /> : skills.length === 0 ? (
              <EmptyState />
            ) : (
              <div className="tblwrap">
                <table>
                  <caption>Skills</caption>
                  <thead><tr><th>Name</th><th>Slug</th><th>Status</th><th>Actions</th></tr></thead>
                  <tbody>
                    {skills.map((s) => (
                      <tr key={s.id}>
                        <td>{s.name}</td>
                        <td><span className="pcode">{s.slug}</span></td>
                        <td>{activeBadge(s.is_active)}</td>
                        <td>
                          <div className="row">
                            <Button variant="ghost" className="sm" disabled={!canManage} title={disabledTitle} onClick={() => { setEditingSkill(s); setEditSkillName(s.name) }}>Edit</Button>
                            {s.is_active ? (
                              <Button variant="danger" className="sm" disabled={!canManage} title={disabledTitle} onClick={() => setDeactivateTarget({ kind: 'skill', item: s })}>Deactivate</Button>
                            ) : (
                              <Button variant="secondary" className="sm" disabled={!canManage || updateSkill.isPending} title={disabledTitle} onClick={() => updateSkill.mutate({ id: s.id, patch: { is_active: true } })}>Reactivate</Button>
                            )}
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {editingSkill ? (
              <form className="card" style={{ marginTop: 16 }} onSubmit={(e) => { e.preventDefault(); updateSkill.mutate({ id: editingSkill.id, patch: { name: editSkillName.trim() } }) }}>
                <h3>Edit skill</h3>
                <div className="field" style={{ marginTop: 12 }}>
                  <Label htmlFor="edit-skill-name">Name</Label>
                  <Input id="edit-skill-name" value={editSkillName} onChange={(e) => setEditSkillName(e.target.value)} disabled={!canManage} />
                </div>
                <p className="small mut">Slug <span className="pcode">{editingSkill.slug}</span> is immutable after creation.</p>
                <div className="row" style={{ marginTop: 12 }}>
                  <Button type="submit" disabled={!canManage || updateSkill.isPending}>{updateSkill.isPending ? 'Saving…' : 'Save skill'}</Button>
                  <Button variant="ghost" type="button" onClick={() => setEditingSkill(null)}>Cancel</Button>
                </div>
                {updateSkill.isError ? <p className="err" role="alert">{errorMessage(updateSkill.error)}</p> : null}
              </form>
            ) : null}
          </div>
          <div className="card">
            <h3>Create skill</h3>
            <form onSubmit={onCreateSkill} noValidate style={{ marginTop: 12 }}>
              <div className="field">
                <Label htmlFor="skill-name">Name *</Label>
                <Input id="skill-name" value={skillName} onChange={(e) => { setSkillName(e.target.value); if (!skillSlugTouched) setSkillSlug(slugify(e.target.value)) }} disabled={!canManage} />
              </div>
              <div className="field">
                <Label htmlFor="skill-slug">Slug *</Label>
                <Input id="skill-slug" value={skillSlug} onChange={(e) => { setSkillSlug(e.target.value); setSkillSlugTouched(true) }} disabled={!canManage} />
                <p className="hint">Immutable after creation.</p>
              </div>
              {createSkill.isError ? <div className="alert a-err" style={{ marginBottom: 12 }}><span>{errorMessage(createSkill.error)}</span></div> : null}
              <Button type="submit" disabled={!canManage || createSkill.isPending} title={disabledTitle} className="w">{createSkill.isPending ? 'Creating…' : 'Create skill'}</Button>
            </form>
          </div>
        </div>
      )}
      {renderDeactivateModal()}
    </div>
  )
}
